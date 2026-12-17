import { io } from "socket.io-client"

export function openInterview({ origin, room, stream, state, remote, fail }) {
  const socket = io(origin, {
    auth: { token: localStorage.getItem("access_token") },
    reconnectionAttempts: 6,
    timeout: 10000
  })
  let servers = []
  let pc, recovery, deadline, joinTimeout
  let previousSocket
  let closed = false

  function reset() {
    clearTimeout(recovery)
    clearTimeout(deadline)
    const previous = pc
    pc = null
    previous?.close()
    remote(null)
  }

  function close() {
    if (closed) return
    closed = true
    clearTimeout(joinTimeout)
    socket.disconnect()
    reset()
  }

  function error(message) {
    if (closed) return
    close()
    fail(message)
  }

  function pair(peer, initiator) {
    reset()
    state("negotiating")
    const connection = pc = new RTCPeerConnection({ iceServers: servers })
    stream.getTracks().forEach(track => connection.addTrack(track, stream))
    const pending = []
    let restarted = false
    const send = (event, payload) => {
      if (pc === connection && socket.connected) socket.emit(event, { peer, ...payload })
    }

    // Serialize incoming SDP and ICE. Ignore work from a previous pairing.
    let chain = Promise.resolve()
    function enqueue(task) {
      chain = chain.then(() => pc === connection && task()).catch(err => {
        if (pc !== connection) return
        console.warn("Interview negotiation failed", err.name)
        error("Media negotiation failed. Retry to establish a new connection.")
      })
    }

    async function offer(iceRestart = false) {
      await connection.setLocalDescription(await connection.createOffer({ iceRestart }))
      send("webrtc_offer", { sdp: connection.localDescription })
    }

    connection.receive = (event, data) => {
      if (data.from_sid !== peer) return
      enqueue(async () => {
        if (event === "ice_candidate") {
          if (!connection.remoteDescription) pending.push(data.candidate)
          else await connection.addIceCandidate(data.candidate)
          return
        }
        await connection.setRemoteDescription(data.sdp)
        for (const candidate of pending.splice(0)) await connection.addIceCandidate(candidate)
        if (event === "webrtc_offer") {
          await connection.setLocalDescription(await connection.createAnswer())
          send("webrtc_answer", { sdp: connection.localDescription })
        }
      })
    }
    connection.onicecandidate = ({ candidate }) => {
      if (candidate) send("ice_candidate", { candidate })
    }
    connection.ontrack = ({ streams }) => {
      if (pc === connection) remote(streams[0])
    }

    function timeout() {
      error("Media connection timed out. Check your network and the server’s TURN configuration.")
    }
    deadline = setTimeout(timeout, 45000)
    connection.onconnectionstatechange = () => {
      if (pc !== connection) return
      const status = connection.connectionState
      if (status === "connected") {
        clearTimeout(recovery)
        clearTimeout(deadline)
        restarted = false
        state("connected")
      } else if (status === "disconnected" || status === "failed") {
        state("reconnecting")
        clearTimeout(deadline)
        deadline = setTimeout(timeout, 30000)
        if (initiator && !restarted) {
          restarted = true
          recovery = setTimeout(() => enqueue(() => offer(true)), 2000)
        }
      }
    }
    if (initiator) enqueue(() => offer())
  }

  socket.on("connect", () => {
    state("joining")
    socket.emit("join_interview", { room_id: room, resume: previousSocket })
    joinTimeout = setTimeout(() => error("The interview server did not respond."), 15000)
  })
  socket.on("room_joined", ({ peer, iceServers }) => {
    clearTimeout(joinTimeout)
    previousSocket = socket.id
    servers = [{ urls: "stun:stun.l.google.com:19302" }, ...iceServers]
    if (peer) start(peer, true)
    else state("waiting")
  })
  function start(peer, initiator) {
    try { pair(peer, initiator) }
    catch { error("Cannot initialize WebRTC. Check browser support and ICE server settings.") }
  }
  socket.on("peer_joined", ({ sid }) => start(sid, false))
  for (const event of ["webrtc_offer", "webrtc_answer", "ice_candidate"]) {
    socket.on(event, data => pc?.receive(event, data))
  }
  socket.on("peer_disconnected", () => {
    reset()
    state("waiting")
  })
  socket.on("room_error", error)
  socket.on("connect_error", () => {
    if (!socket.active) error("Your session was rejected. Sign in again.")
    else state("reconnecting")
  })
  socket.on("disconnect", () => {
    if (closed) return
    clearTimeout(joinTimeout)
    reset()
    if (socket.active) state("reconnecting")
    else error("The server closed your session. Retry to rejoin.")
  })
  socket.io.on("reconnect_failed", () => error("Cannot reach the interview server. Check your connection."))

  return {
    close,
    async replaceVideo(track) {
      const sender = pc?.getSenders().find(s => s.track?.kind === "video")
      if (!sender) throw new Error("No video sender")
      await sender.replaceTrack(track)
    }
  }
}

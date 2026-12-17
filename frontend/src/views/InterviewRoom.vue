<template>
  <div class="relative flex flex-col bg-white rounded-2xl overflow-hidden shadow-2xl border border-gray-200" style="height: 90vh;">
    
    <!-- Header Bar -->
    <div class="bg-gray-50 border-b border-gray-200 px-3 py-3 flex flex-wrap gap-2 items-center justify-between flex-shrink-0">
      <div class="flex items-center space-x-3">
        <div class="w-9 h-9 bg-indigo-600 rounded-lg flex items-center justify-center shadow-md">
          <Video class="w-5 h-5 text-white" />
        </div>
        <div>
          <div class="flex items-center space-x-2">
            <h2 class="text-gray-900 font-bold text-base">Virtual Interview Room</h2>
            <span v-if="callActive" class="flex items-center space-x-1 px-2 py-0.5 bg-green-600/20 border border-green-500/30 rounded-full">
              <span class="w-1.5 h-1.5 bg-green-400 rounded-full animate-pulse"></span>
              <span class="text-green-400 text-[10px] font-bold uppercase tracking-wider">Live</span>
            </span>
            <span v-else-if="connectionState === 'connecting'" class="px-2 py-0.5 bg-yellow-500/20 border border-yellow-500/30 rounded-full text-yellow-400 text-[10px] font-bold uppercase tracking-wider">
              Connecting...
            </span>
            <span v-else class="px-2 py-0.5 bg-gray-200 rounded-full text-gray-600 text-[10px] font-bold uppercase tracking-wider">
              {{ statusMessage }}
            </span>
          </div>
          <p class="text-gray-500 text-xs mt-0.5">
            {{ role === 'company' 
              ? 'Candidate: ' + (applicationDetails?.student_name || 'Loading...') 
              : 'Company: ' + (applicationDetails?.company || applicationDetails?.job?.company_name || applicationDetails?.company_name || 'Loading...') }}
          </p>
        </div>
      </div>

      <!-- Call Timer & End -->
      <div class="flex items-center space-x-3">
        <div v-if="callActive" class="text-gray-700 text-sm font-mono bg-white px-3 py-1.5 rounded-lg border border-gray-200 shadow-sm">
          {{ callDuration }}
        </div>
        <button @click="endCall" class="flex items-center px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-sm font-bold rounded-lg transition shadow-md">
          <PhoneOff class="w-4 h-4 mr-2" /> End Call
        </button>
      </div>
    </div>

    <!-- Main Content -->
    <div class="flex-1 flex flex-col lg:flex-row overflow-auto">
      
      <!-- Video Area -->
      <div class="flex-1 min-h-96 min-w-0 relative bg-gray-100 flex flex-col">
        
        <!-- Waiting / Error State -->
        <div v-if="!callActive" class="absolute inset-0 flex flex-col items-center justify-center text-center px-5 pb-24 z-10">
          <div v-if="statusMessage" class="flex flex-col items-center">
            <div class="hidden md:flex w-20 h-20 bg-indigo-50 border-2 border-indigo-200 rounded-full items-center justify-center mb-6 shadow-sm">
              <Loader2 v-if="connectionState === 'connecting'" class="w-10 h-10 text-indigo-500 animate-spin" />
              <Users v-else class="w-10 h-10 text-indigo-500" />
            </div>
            <h3 class="text-gray-900 text-xl font-bold mb-2">{{ statusMessage }}</h3>
            <p class="text-gray-500 text-sm max-w-sm">{{ statusSubtext }}</p>
            <button v-if="connectionState === 'error'" class="mt-4 rounded-lg px-4 py-2 bg-indigo-600 text-white" @click="join">Retry</button>
          </div>
        </div>

        <button v-if="blocked && callActive" class="absolute top-4 left-4 bg-white rounded-lg p-3 z-20" @click="playRemote">Play audio and video</button>
        <p v-if="notice" class="absolute top-16 left-4 bg-white p-2 z-20" role="alert">{{ notice }}</p>
        <!-- Remote Video (full screen) -->
        <video 
          ref="remoteVideo"
          autoplay 
          playsinline
          class="absolute inset-0 w-full h-full object-contain transition-opacity duration-500"
          :class="callActive ? 'opacity-100' : 'opacity-0'"
        ></video>

        <!-- Remote video placeholder when active but no stream -->
        <div v-if="callActive && !remoteStreamActive" class="absolute inset-0 flex items-center justify-center bg-gray-100">
          <div class="text-center">
            <div class="w-24 h-24 bg-white border border-gray-200 rounded-full flex items-center justify-center mx-auto mb-3 shadow-sm">
              <User class="w-12 h-12 text-gray-300" />
            </div>
            <p class="text-gray-500 text-sm font-medium">Camera is off</p>
          </div>
        </div>

        <!-- Local Video (Picture-in-Picture) -->
        <div v-show="localStream && connectionState !== 'error'" class="absolute bottom-24 right-4 w-28 h-20 md:w-44 md:h-32 bg-gray-900 rounded-xl overflow-hidden shadow-xl border border-gray-300  z-20">
          <video 
            ref="localVideo" 
            autoplay 
            muted 
            playsinline
            class="w-full h-full object-cover"
            :class="(videoEnabled || screenSharing) ? 'opacity-100' : 'opacity-0'"
          ></video>
          <div v-if="!videoEnabled && !screenSharing" class="absolute inset-0 flex items-center justify-center bg-gray-900">
            <VideoOff class="w-8 h-8 text-gray-400" />
          </div>
          <span class="absolute bottom-1.5 left-2 text-white text-[9px] font-bold bg-black/60 px-1.5 py-0.5 rounded">
            You ({{ role }})
          </span>
        </div>

        <!-- Controls Bar -->
        <div class="absolute bottom-0 left-0 right-0 pb-4 flex justify-center z-20">
          <div class="flex items-center space-x-3 bg-white/90 backdrop-blur-md border border-gray-200 rounded-2xl px-6 py-3 shadow-xl">
            
            <!-- Mic -->
            <button 
              @click="toggleMic"
              class="w-12 h-12 rounded-full flex items-center justify-center transition-all shadow-sm"
              :class="micEnabled ? 'bg-gray-100 hover:bg-gray-200 text-gray-700' : 'bg-red-50 hover:bg-red-100 text-red-600'"
              :title="micEnabled ? 'Mute' : 'Unmute'"
            >
              <Mic v-if="micEnabled" class="w-5 h-5" />
              <MicOff v-else class="w-5 h-5" />
            </button>

            <!-- Camera -->
            <button 
              @click="toggleVideo"
              class="w-12 h-12 rounded-full flex items-center justify-center transition-all shadow-sm"
              :class="videoEnabled ? 'bg-gray-100 hover:bg-gray-200 text-gray-700' : 'bg-red-50 hover:bg-red-100 text-red-600'"
              :title="videoEnabled ? 'Turn off camera' : 'Turn on camera'"
            >
              <Video v-if="videoEnabled" class="w-5 h-5" />
              <VideoOff v-else class="w-5 h-5" />
            </button>

            <!-- Screen Share -->
            <button 
              @click="toggleScreenShare" :disabled="!callActive || sharingBusy"
              class="w-12 h-12 rounded-full flex items-center justify-center transition-all shadow-sm"
              :class="screenSharing ? 'bg-indigo-100 hover:bg-indigo-200 text-indigo-700' : 'bg-gray-100 hover:bg-gray-200 text-gray-700'"
              :title="screenSharing ? 'Stop sharing' : 'Share screen'"
            >
              <MonitorUp class="w-5 h-5" />
            </button>

            <!-- End Call (center, prominent) -->
            <button 
              @click="endCall"
              class="w-14 h-14 bg-red-600 hover:bg-red-700 text-white rounded-full flex items-center justify-center transition shadow-xl scale-110"
            >
              <PhoneOff class="w-6 h-6" />
            </button>

          </div>
        </div>
      </div>

      <!-- Right Panel: Notes / Candidate Info -->
      <div class="w-full lg:w-80 bg-white border-l border-gray-200 flex flex-col overflow-auto flex-shrink-0">
        
        <!-- Candidate Info (Company View) -->
        <div v-if="role === 'company' && applicationDetails" class="p-4 border-b border-gray-200">
          <h3 class="text-gray-500 text-xs font-bold uppercase tracking-wider mb-3 flex items-center">
            <User class="w-3.5 h-3.5 mr-1.5 text-indigo-500" /> Candidate Overview
          </h3>
          <div class="bg-gray-50 border border-gray-100 rounded-xl p-3 space-y-2">
            <div class="flex items-center space-x-2">
              <img v-if="applicationDetails.profile_picture_url" :src="applicationDetails.profile_picture_url" class="w-10 h-10 rounded-full object-cover border border-gray-200" />
              <div v-else class="w-10 h-10 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-600 font-bold">
                {{ applicationDetails.student_name?.charAt(0) }}
              </div>
              <div>
                <p class="text-gray-900 text-sm font-bold">{{ applicationDetails.student_name }}</p>
                <p class="text-gray-500 text-xs">{{ applicationDetails.branch }} • {{ applicationDetails.cgpa }} CGPA</p>
              </div>
            </div>
            <a v-if="applicationDetails.resume_path" :href="applicationDetails.resume_path" target="_blank" class="flex items-center justify-center w-full py-1.5 bg-indigo-50 hover:bg-indigo-100 text-indigo-600 text-xs font-bold rounded-lg border border-indigo-200 transition">
              <FileText class="w-3.5 h-3.5 mr-1.5" /> View Resume
            </a>
          </div>
        </div>

        <!-- Notes / Tips -->
        <div class="flex-1 p-4 flex flex-col overflow-hidden">
          <h3 class="text-gray-500 text-xs font-bold uppercase tracking-wider mb-3 flex items-center">
            <ClipboardList class="w-3.5 h-3.5 mr-1.5 text-amber-500" />
            {{ role === 'company' ? 'Private Notes' : 'Interview Tips' }}
          </h3>

          <!-- Company: Note taking -->
          <div v-if="role === 'company'" class="flex-1 flex flex-col">
            <textarea 
              v-model="notes" 
              class="flex-1 w-full bg-white border border-gray-300 text-gray-900 rounded-xl p-3 text-sm resize-none focus:outline-none focus:border-indigo-500 placeholder-gray-400 shadow-sm"
              placeholder="Technical skills, communication, red flags..."
            ></textarea>
            <button 
              @click="saveNotes" 
              :disabled="savingNotes"
              class="mt-3 w-full py-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-sm rounded-xl transition flex items-center justify-center"
            >
              <Check v-if="notesSaved" class="w-4 h-4 mr-2 text-green-300" />
              <Loader2 v-else-if="savingNotes" class="w-4 h-4 mr-2 animate-spin" />
              {{ notesSaved ? 'Saved!' : savingNotes ? 'Saving...' : 'Save Notes' }}
            </button>
          </div>

          <!-- Student: Tips -->
          <div v-else class="space-y-3">
            <div v-for="tip in interviewTips" :key="tip.title" class="flex items-start space-x-3 bg-gray-50 rounded-xl p-3 border border-gray-200">
              <div class="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center flex-shrink-0">
                <Check class="w-4 h-4 text-green-600" />
              </div>
              <div>
                <p class="text-gray-900 text-sm font-bold">{{ tip.title }}</p>
                <p class="text-gray-500 text-xs mt-0.5 leading-relaxed">{{ tip.desc }}</p>
              </div>
            </div>
          </div>
        </div>
        <!-- Company: Actions -->
        <div v-if="role === 'company' && applicationDetails && currentStatus === 'interview'" class="border-t border-gray-200 p-4">
          <h3 class="text-gray-500 text-xs font-bold uppercase tracking-wider mb-3 flex items-center">
            <Check class="w-3.5 h-3.5 mr-1.5 text-green-500" /> Quick Actions
          </h3>
          <div class="grid grid-cols-2 gap-2 mb-3">
            <button @click="updateStatus('selected')"
              :disabled="updatingStatus"
              class="py-2 rounded-lg text-xs font-bold transition border shadow-sm"
              :class="currentStatus === 'selected' ? 'bg-amber-500 text-white border-amber-600' : 'bg-white text-gray-700 border-gray-200 hover:border-amber-500 hover:text-amber-600'"
            >Select ✓</button>
            <button @click="updateStatus('rejected')"
              :disabled="updatingStatus"
              class="py-2 rounded-lg text-xs font-bold transition border shadow-sm"
              :class="currentStatus === 'rejected' ? 'bg-red-600 text-white border-red-600' : 'bg-white text-gray-700 border-gray-200 hover:border-red-500 hover:text-red-600'"
            >Reject ✗</button>
          </div>
          <p v-if="statusUpdated" class="text-green-400 text-xs font-semibold text-center mt-1">✓ Status updated</p>
          <p v-if="updatingStatus" class="text-gray-400 text-xs text-center mt-1">Updating...</p>
        </div>

      </div>
    </div>

    <!-- Post-Interview Outcome Banner -->
    <div v-if="showOutcomeBanner" class="absolute inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
      <div class="bg-white border border-gray-200 rounded-3xl p-8 max-w-md w-full mx-4 text-center shadow-2xl">
        <div class="w-16 h-16 bg-indigo-50 rounded-full flex items-center justify-center mx-auto mb-4 border border-indigo-100">
          <PhoneOff class="w-8 h-8 text-indigo-500" />
        </div>
        <h3 class="text-gray-900 text-xl font-bold mb-2">Interview Ended</h3>
        <p class="text-gray-500 text-sm mb-6">The call has ended. {{ role === 'company' ? 'Please update the candidate status before leaving.' : 'Thank you for attending! You will hear back from the company soon.' }}</p>
        <div v-if="role === 'company' && currentStatus === 'interview'" class="grid grid-cols-2 gap-3 mb-4">
          <button @click="quickUpdateAndLeave('selected')" class="py-3 px-4 bg-amber-600 hover:bg-amber-700 text-white rounded-xl font-bold text-sm transition">Mark Selected</button>
          <button @click="quickUpdateAndLeave('rejected')" class="py-3 px-4 bg-red-700 hover:bg-red-800 text-white rounded-xl font-bold text-sm transition">Mark Rejected</button>
        </div>
        <p role="alert" v-if="notice">{{ notice }}</p>
        <button @click="leaveRoom" class="w-full py-3 px-6 bg-gray-700 hover:bg-gray-600 text-white rounded-xl font-semibold text-sm transition">Leave Room</button>
      </div>
    </div>
  </div>
</template>

<script>
import { openInterview } from "../services/interviewCall.js"
import api from '../api/axios.js'
import { Video, VideoOff, PhoneOff, Mic, MicOff, MonitorUp, ClipboardList, User, FileText, Check, Loader2, Users } from "lucide-vue-next"

export default {
  name: "InterviewRoom",
  components: { Video, VideoOff, PhoneOff, Mic, MicOff, MonitorUp, ClipboardList, User, FileText, Check, Loader2, Users },
  data() {
    return {
      applicationId: this.$route.params.id,
      role: localStorage.getItem("role"),
      applicationDetails: null,
      
      // WebRTC
      call: null,
      display: null,
      sharingBusy: false,
      generation: 0,
      problem: "",
      notice: "",
      blocked: false,
      localStream: null,

      
      // UI States
      callActive: false,
      remoteStreamActive: false,
      connectionState: "waiting",
      micEnabled: true,
      videoEnabled: true,
      screenSharing: false,
      
      // Notes
      notes: "",
      savingNotes: false,
      notesSaved: false,
      
      // Company Actions
      currentStatus: "",
      updatingStatus: false,
      statusUpdated: false,
      showOutcomeBanner: false,
      
      // Timer
      callStartTime: null,
      callDuration: "00:00",
      timerInterval: null,

      interviewTips: [
        { title: "Be Confident", desc: "Speak clearly and maintain eye contact with the camera." },
        { title: "Have Resume Ready", desc: "Be prepared to walk through any project in detail." },
        { title: "Ask Questions", desc: "Interviewing is a two-way street — your questions matter." },
        { title: "Good Lighting", desc: "Make sure your face is well lit. Sit facing a window." }
      ]
    }
  },
  computed: {
    statusMessage() {
      return {
        connecting: "Setting up your camera and microphone…",
        joining: "Joining interview…",
        waiting: "Waiting for the other participant…",
        negotiating: "Connecting audio and video…",
        reconnecting: "Reconnecting…",
        error: "Unable to join"
      }[this.connectionState]
    },
    statusSubtext() {
      if (this.connectionState === "error") return this.problem
      if (this.connectionState === "waiting") return "Keep this tab open. The other participant can join from their dashboard."
      return ""
    }
  },
  mounted() {
    this.join()
  },
  beforeUnmount() {
    this.cleanupAll()
  },
  methods: {
    async join() {
      this.cleanupAll()
      const generation = this.generation
      this.connectionState = "joining"
      this.notice = ""
      try {
        const student = this.role === "student"
        const { data } = await api.get(student ? "/student/applications" : `/company/application/${this.applicationId}`)
        if (generation !== this.generation) return
        const details = student ? data.find(a => a.application_id == this.applicationId) : data
        if (details?.status !== "interview" || !details.interview_date)
          return this.fail("No scheduled interview is available for this account.")
        if (!this.applicationDetails) this.notes = details.feedback || ""
        this.applicationDetails = details
        this.currentStatus = details.status
        if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia)
          return this.fail("Open the interview over HTTPS or localhost in a browser with camera support.")
        this.connectionState = "connecting"
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: { echoCancellation: true, noiseSuppression: true }
        })
        if (generation !== this.generation) {
          stream.getTracks().forEach(track => track.stop())
          return
        }
        this.localStream = stream
        this.$refs.localVideo.srcObject = stream
        for (const track of stream.getTracks()) {
          track.enabled = track.kind === "video" ? this.videoEnabled : this.micEnabled
          track.onended = () => this.fail("A device disconnected. Check your camera and microphone.")
        }
        this.connectionState = "joining"
        this.call = openInterview({
          origin: new URL(api.defaults.baseURL, location.href).origin,
          room: this.applicationId, stream,
          state: status => {
            this.connectionState = status
            this.callActive = status === "connected"
            if (this.callActive) this.startTimer()
            else this.stopTimer()
          },
          remote: media => {
            if (this.$refs.remoteVideo) this.$refs.remoteVideo.srcObject = media
            this.remoteStreamActive = !!media
            this.blocked = false
            if (media) this.playRemote()
            else this.releaseDisplay()
          },
          fail: message => this.fail(message)
        })
      } catch (err) {
        if (generation !== this.generation) return
        this.fail({
          NotAllowedError: "Allow camera and microphone access in your browser settings.",
          NotFoundError: "Connect a camera and microphone before retrying.",
          NotReadableError: "Close other applications using your camera or microphone."
        }[err.name] || "Could not start the interview. Check your connection and account.")
      }
    },

    async playRemote() {
      const video = this.$refs.remoteVideo
      try {
        await video.play()
        this.blocked = false
      } catch {
        this.blocked = !!video.srcObject
      }
    },

    fail(message) {
      this.cleanupAll()
      this.problem = message
      this.connectionState = "error"
    },

    toggleMic() {
      if (this.localStream) {
        const track = this.localStream.getAudioTracks()[0]
        if (track) {
          track.enabled = !track.enabled
          this.micEnabled = track.enabled
        }
      }
    },

    toggleVideo() {
      if (this.localStream) {
        const track = this.localStream.getVideoTracks()[0]
        if (track) {
          track.enabled = !track.enabled
          this.videoEnabled = track.enabled
        }
      }
    },

    releaseDisplay() {
      this.display?.getTracks().forEach(track => track.stop())
      this.display = null
      this.screenSharing = false
      if (this.$refs.localVideo) this.$refs.localVideo.srcObject = this.localStream
    },

    async toggleScreenShare() {
      if (this.display) return this.stopScreenShare()
      this.sharingBusy = true
      this.notice = ""
      const call = this.call
      let display
      try {
        display = await navigator.mediaDevices.getDisplayMedia({ video: true })
        if (!this.callActive || this.call !== call) return
        const track = display.getVideoTracks()[0]
        await call.replaceVideo(track)
        if (!this.callActive || this.call !== call) return
        this.display = display
        this.screenSharing = true
        this.$refs.localVideo.srcObject = display
        track.onended = () => this.stopScreenShare()
        if (track.readyState === "ended") await this.stopScreenShare()
      } catch (err) {
        if (err.name !== "NotAllowedError") this.notice = "Screen sharing failed. Check browser support and permissions."
      } finally {
        if (display !== this.display) display?.getTracks().forEach(track => track.stop())
        this.sharingBusy = false
      }
    },

    async stopScreenShare() {
      this.releaseDisplay()
      try {
        await this.call?.replaceVideo(this.localStream.getVideoTracks()[0])
      } catch {
        this.notice = "Camera could not be restored. Rejoin to retry."
      }
    },

    endCall() {
      this.cleanupAll()
      this.showOutcomeBanner = true
    },

    leaveRoom() {
      this.$router.replace(`/${this.role}`)
    },

    async updateStatus(newStatus) {
      if (this.updatingStatus) return
      this.updatingStatus = true
      this.statusUpdated = false
      try {
        await api.patch(`/company/application/${this.applicationId}`, {
          status: newStatus
        })
        this.currentStatus = newStatus
        this.statusUpdated = true
        setTimeout(() => { this.statusUpdated = false }, 3000)
      } catch (e) {
        this.notice = e.response?.data?.message || "Could not save the result."
      } finally {
        this.updatingStatus = false
      }
    },

    async quickUpdateAndLeave(newStatus) {
      await this.updateStatus(newStatus)
      if (this.currentStatus === newStatus) this.leaveRoom()
    },

    cleanupAll() {
      this.generation++
      this.stopTimer()
      this.callActive = false
      this.call?.close()
      this.call = null
      this.localStream?.getTracks().forEach(track => track.stop())
      this.localStream = null
      this.releaseDisplay()
    },

    startTimer() {
      if (this.timerInterval) return
      this.callStartTime ??= Date.now()
      this.timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - this.callStartTime) / 1000)
        const m = String(Math.floor(elapsed / 60)).padStart(2, "0")
        const s = String(elapsed % 60).padStart(2, "0")
        this.callDuration = `${m}:${s}`
      }, 1000)
    },

    stopTimer() {
      if (this.timerInterval) {
        clearInterval(this.timerInterval)
        this.timerInterval = null
      }
    },

    async saveNotes() {
      if (!this.notes.trim()) return
      this.savingNotes = true
      this.notesSaved = false
      try {
        await api.patch(`/company/application/${this.applicationId}`, {
          feedback: this.notes
        })
        this.notesSaved = true
        setTimeout(() => { this.notesSaved = false }, 3000)
      } catch (e) {
        this.notice = "Could not save notes. Please retry."
      } finally {
        this.savingNotes = false
      }
    }
  }
}
</script>

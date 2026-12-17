"""One authenticated socket per role per application, in a single threaded worker."""
import base64
import hashlib
import hmac
import os
import time
from threading import RLock

from flask import request, session
from flask_jwt_extended import decode_token
from flask_jwt_extended.exceptions import JWTExtendedException
from flask_socketio import emit
from jwt.exceptions import InvalidTokenError

from app.models import Application, User, db


def turn_servers(user_id):
    urls = [url.strip() for url in os.getenv("TURN_URLS", "").split(",")
            if url.strip().startswith(("turn:", "turns:"))]
    secret = os.getenv("TURN_SHARED_SECRET")
    if not urls or not secret:
        return []
    username = f"{int(time.time()) + 14400}:{user_id}"
    digest = hmac.new(secret.encode(), username.encode(), hashlib.sha1).digest()
    return [dict(urls=urls, username=username, credential=base64.b64encode(digest).decode())]


def participant(user_id, room):
    user = db.session.get(User, user_id)
    application = db.session.get(Application, room)
    if not (user and user.is_active and application and application.status == "interview"
            and application.interview_date):
        return None
    student, company = application.student, application.job.company
    if student.is_blacklisted or company.is_blacklisted or company.approval_status != "approved":
        return None
    if user.role == "student" and student.user_id == user.id:
        return "student"
    if user.role == "company" and company.user_id == user.id:
        return "company"


def register_socket_handlers(sio):
    lock = RLock()
    rooms = {}
    memberships = {}

    @sio.on("connect")
    def connect(auth=None):
        try:
            claims = decode_token(auth["token"])
            if claims["type"] != "access":
                return False
            session["uid"] = int(claims["sub"])
            session["expiry"] = claims["exp"]
        except (InvalidTokenError, JWTExtendedException, ValueError, KeyError, TypeError):
            return False

    @sio.on("join_interview")
    def join(data):
        sid = request.sid
        room = str(data.get("room_id", "")) if isinstance(data, dict) else ""
        if not room.isascii() or not room.isdigit() or len(room) > 10 or int(room) > 2147483647:
            return emit("room_error", "Invalid interview link.")
        room = str(int(room))
        role = participant(session["uid"], int(room))
        if not role or time.time() >= session["expiry"]:
            return emit("room_error", "This interview is unavailable for your account.")
        with lock:
            if sid in memberships:
                return emit("room_error", "Already in an interview.")
            peers = rooms.setdefault(room, {})
            # Only the reconnecting client remembers its previous socket ID.
            # Recheck account ownership above before replacing a stale connection.
            previous = peers.get(role)
            if previous and data.get("resume") == previous:
                memberships.pop(previous)
                del peers[role]
                emit("room_error", "This connection was replaced.", to=previous)
            elif previous:
                return emit("room_error", "Close your other interview tab and retry.")
            other = next(iter(peers.values()), None)
            peers[role] = sid
            memberships[sid] = (room, role)
            if other:
                emit("peer_joined", {"sid": sid}, to=other)
            emit("room_joined", {"peer": other, "iceServers": turn_servers(session["uid"])})

    def relay(event, key, data):
        if not isinstance(data, dict) or not isinstance(data.get(key), dict):
            return
        with lock:
            member = memberships.get(request.sid)
            if not member or time.time() >= session["expiry"]:
                return
            room, role = member
            other = rooms[room].get("student" if role == "company" else "company")
            if other and other == data.get("peer"):
                emit(event, {key: data[key], "from_sid": request.sid}, to=other)

    @sio.on("webrtc_offer")
    def offer(data):
        relay("webrtc_offer", "sdp", data)

    @sio.on("webrtc_answer")
    def answer(data):
        relay("webrtc_answer", "sdp", data)

    @sio.on("ice_candidate")
    def candidate(data):
        relay("ice_candidate", "candidate", data)

    @sio.on("leave_interview")
    @sio.on("disconnect")
    def leave(reason=None):
        with lock:
            member = memberships.pop(request.sid, None)
            if member:
                room, role = member
                peers = rooms[room]
                del peers[role]
                if peers:
                    emit("peer_disconnected", {"sid": request.sid}, to=next(iter(peers.values())))
                else:
                    del rooms[room]

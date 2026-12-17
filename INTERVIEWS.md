# Run and verify an interview

## Local test

Run the backend on port 5000 and Vite on port 5173. Open the site on localhost in separate browser profiles (one student and one approved company). Vite forwards both `/api` and `/socket.io` to Flask. The Docker frontend uses [Nginx](frontend/nginx.conf) for the same paths. For separate hosting, set `VITE_API_BASE_URL=https://api.example.org/api` before building the frontend. The backend must accept Socket.IO at its root.

1. Shortlist the student and schedule an interview. The calendar input uses IST. Verify both invitations open the same application, including when signed out. The room allows entry while a scheduled application has interview status. There is no enforced start-time window.
2. Allow camera and microphone access. Both participants should see Live, a single running timer and remote video. Check audio using headphones. Deny access and check that retry works after restoring permission.
3. Try a duplicate tab. It should report an existing participant without interrupting the call. Refresh one participant and verify that the remaining browser reconnects.
4. Share a window. Stop from the browser and then from the app in a second attempt. Verify that the camera returns and the browser capture indicator disappears. End the call while sharing and check that all devices stop.
5. Save notes and mark an outcome. Verify the company sees its notes and the student cannot reopen a completed interview.

Run isolated tests without production credentials or email delivery.

```sh
(cd backend && venv/bin/python -m unittest discover -s tests)
(cd frontend && npm run build)
```

## Public hosting

Set `APP_BASE_URL` in the backend and Celery environments to the public HTTPS frontend origin. Use one Gunicorn process and one backend replica. Socket membership is in memory. More replicas require shared membership, a Socket.IO message queue and sticky routing. Redis currently handles caching and Celery.

The optional Caddy overlay serves the whole app over HTTPS. Point a real domain at the host and make TCP ports 80 and 443 reachable before starting it. Replace the example domain.

```sh
INTERVIEW_DOMAIN=jobs.example.org FRONTEND_BIND=127.0.0.1:8080 \
  docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build
```

## TURN for separate networks

Use a public Coturn server or a provider supporting time-limited HMAC-SHA1 TURN REST credentials. Generate a random shared secret with `openssl rand -hex 32`. Set these variables only on the backend, then restart it.

```dotenv
TURN_URLS=turn:relay.example.org:3478?transport=udp,turn:relay.example.org:3478?transport=tcp
TURN_SHARED_SECRET=<same secret as the TURN service>
```

The browser receives four-hour credentials on authorized room entry. Older `VITE_TURN_*` values are ignored. Retire any old static accounts on the relay. Without these backend settings the browser can still connect directly using STUN, but restrictive networks may fail.

For a dedicated Linux Coturn host, install Coturn and set `TURN_HOST`, `TURN_PUBLIC_IP`, `TURN_LOCAL_IP` and `TURN_SHARED_SECRET` in a privileged shell. Set `TURN_GROUP` and `TURN_SERVICE` if the distribution uses names other than turnserver and coturn respectively. Run `bash setup_turn_server.sh` there. This backs up and replaces /etc/turnserver.conf and restarts the service. Forward TCP and UDP 3478 and UDP 49160–49260 to the host. The script configures plain TURN over TCP and UDP. For TLS-only networks, configure a certified TURN TLS listener separately and include its `turns:` URL.

Test across Wi-Fi and mobile data. In Chrome open `chrome://webrtc-internals` and check the selected pair and increasing inbound bytes. A direct connection does not verify TURN. To verify the relay, temporarily add `iceTransportPolicy: "relay"` to the RTCPeerConnection configuration in a test build and confirm a selected relay pair on both sides. Remove that override before release.

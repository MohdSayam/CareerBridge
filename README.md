# CareerBridge

I built CareerBridge for my Modern Application Development course at IIT Madras. When you apply for several campus jobs, it’s easy to lose track of which companies have replied. I wanted students to see their applications, shortlists and interview times together.

After the course ended, I kept working on it. I added video interviews so a student can check the time and take the call from the same dashboard.

[Open CareerBridge](https://frontend-zeta-opal-iuysvy4bmk.vercel.app/) · [Dashboard screenshots](https://mohdsayam.github.io/#careerbridge) · [Find a file](#folder-structure) · [Run locally](#getting-started) · [Deployment](#deployment)

| Student dashboard | Recruiter dashboard |
| --- | --- |
| ![Sample student applications and upcoming interviews](docs/student.webp) | ![Sample job openings, applicant counts and interviews](docs/company.webp) |

## Key Features

### Students

- Complete a profile, upload a PDF resume and browse approved openings.
- Apply for a job and follow its progress from the application to the placement record.
- See upcoming interviews and join a video call from the browser.

### Recruiters

- Register a company, submit openings for approval and close jobs when hiring ends.
- Review applicants for each job, shortlist candidates and schedule interviews.
- Update the decision after the call and record a placement with its joining date.

### Placement staff

- Review companies and job postings before students see them.
- Search student and company records and manage account access.
- Check applications, interviews and placements across the campus.

## 🛠️ Tech Stack

| Part | What I used it for |
| --- | --- |
| Vue 3, Vue Router and Vite | Build the dashboards and open the correct pages for each role |
| Tailwind CSS, Lucide and Chart.js | Style the interface and display placement statistics |
| Axios and Flask | Send requests from the browser to the Python API |
| Flask-JWT-Extended and Google Sign-In | Identify the signed-in user and support Google login |
| PostgreSQL and SQLAlchemy | Link students, companies, openings, applications and placements |
| Redis, Celery and Flask-Mail | Cache data, queue emails and schedule reminders and reports |
| Cloudinary | Store profile images and PDF resumes |
| Flask-SocketIO and WebRTC | Exchange connection details, then carry audio, video and screen sharing |
| Docker Compose, Gunicorn and Nginx | Run the services, serve Vue and forward API and interview traffic |

## Folder Structure

```text
CareerBridge/
├── frontend/                  Vue pages, navigation and browser video calls
├── backend/                   Flask API, database models, jobs and tests
├── docs/
│   ├── student.webp           Student dashboard screenshot
│   └── company.webp           Recruiter dashboard screenshot
├── docker-compose.yml         Runs the app, Redis, worker and scheduler
├── docker-compose.https.yml   Adds a Caddy HTTPS proxy for a public domain
├── setup_turn_server.sh       Configures a separate Coturn relay host
├── fix_turn_config.sh         Runs the same relay setup again
├── .gitignore                 Excludes local settings, builds and database snapshots
└── README.md                  Project overview, setup and deployment
```

### Frontend · [frontend/](frontend/)

Start at [main.js](frontend/src/main.js). It starts Vue and installs the router and Google login. [App.vue](frontend/src/App.vue) displays the current page and shared notifications.

| Folder | What happens here |
| --- | --- |
| [src/router/](frontend/src/router/) | Maps URLs to pages. An interview link opens the student or company view according to the signed-in role. |
| [src/views/public_views/](frontend/src/views/public_views/) | Home, sign-in, registration and the verification code form. |
| [src/views/student_views/](frontend/src/views/student_views/) | Students complete their profile, find jobs, apply and review the outcome. |
| [src/views/company_views/](frontend/src/views/company_views/) | Recruiters manage openings, inspect individual applications and schedule interviews. |
| [src/views/admin_views/](frontend/src/views/admin_views/) | Placement staff approve companies and jobs and review records across all three dashboards. |
| [src/layouts/](frontend/src/layouts/) and [src/components/](frontend/src/components/) | Each role gets its own navigation. Pages share a loading indicator and notifications. |
| [src/api/](frontend/src/api/) | [axios.js](frontend/src/api/axios.js) sets the API address and attaches the login token to requests. |
| [src/services/](frontend/src/services/) | [interviewCall.js](frontend/src/services/interviewCall.js) connects the browsers and handles a peer leaving or reconnecting. |
| [src/utils/](frontend/src/utils/) | Formats interview times in Indian Standard Time and handles company access messages. |
| [public/](frontend/public/) | Static images and icons served directly by the frontend. |

<details>
<summary><strong>Frontend files</strong> — open the full file tree</summary>

```text
frontend/
├── src/
│   ├── main.js                       Starts Vue and registers plugins
│   ├── App.vue                       Shows the current route and toast messages
│   ├── style.css                     Shared styles and Tailwind settings
│   ├── router/index.js               Page URLs, role checks and interview redirects
│   ├── api/axios.js                  API requests, login tokens and expired sessions
│   ├── components/
│   │   ├── Loader.vue                Loading indicator
│   │   └── Toast.vue                 Success, error and information messages
│   ├── layouts/
│   │   ├── AdminLayout.vue           Placement staff navigation
│   │   ├── CompanyLayout.vue         Recruiter navigation
│   │   └── StudentLayout.vue         Student navigation
│   ├── services/interviewCall.js     Socket events, WebRTC and call recovery
│   ├── utils/
│   │   ├── companyAccess.js          Redirects pending or restricted companies
│   │   └── formatDate.js             Displays dates and times in IST
│   └── views/
│       ├── InterviewRoom.vue         Camera, microphone, screen sharing and call controls
│       ├── public_views/
│       │   ├── Home.vue              Introduces the portal
│       │   ├── Login.vue             Password and Google login
│       │   └── Register.vue          Account type, registration and email verification
│       ├── student_views/
│       │   ├── StudentOnboarding.vue    Collects missing profile details
│       │   ├── StudentProfile.vue       Updates education, photo and resume
│       │   ├── StudentDashboard.vue     Application counts and upcoming interviews
│       │   ├── StudentJobs.vue          Lists openings and accepts applications
│       │   ├── StudentJobDetails.vue    Shows requirements and the application deadline
│       │   ├── StudentApplications.vue  Tracks submitted applications
│       │   └── StudentPlacements.vue    Displays the student's placement records
│       ├── company_views/
│       │   ├── PendingApproval.vue          Explains why access is limited
│       │   ├── CompanyDashboard.vue         Summarizes hiring and upcoming interviews
│       │   ├── CompanyProfile.vue           Updates company details and image
│       │   ├── CompanyJobs.vue              Creates, edits and closes openings
│       │   ├── CompanyApplicants.vue        Lists applicants for the selected opening
│       │   ├── CompanyApplicantDetails.vue  Reviews one candidate and records decisions
│       │   └── CompanyInterviews.vue        Lists scheduled interviews
│       └── admin_views/
│           ├── AdminDashboard.vue    Campus totals and charts
│           ├── Companies.vue         Searches companies and handles approvals
│           ├── Students.vue          Looks up students and manages access
│           ├── Jobs.vue              Reviews submitted job postings
│           ├── Applications.vue      Lists applications across companies
│           ├── AdminInterviews.vue   Shows scheduled interviews
│           ├── AdminPlacements.vue   Placement page used by the router
│           └── Placements.vue        Alternate placement list outside the active routes
├── public/
│   ├── favicon.svg                   Tab icon and navigation logo
│   ├── auth-bg.jpg                   Authentication background image
│   ├── hero_dashboard.jpg            Dashboard image
│   ├── logo.jpg                      Logo image
│   └── icons.svg                     Icon collection
├── .env.sample                       Public browser settings
├── .dockerignore                     Keeps local files out of the build context
├── index.html                        HTML entry point
├── package.json                      Dependencies and development commands
├── package-lock.json                 Exact npm dependency versions
├── vite.config.js                    Local API and Socket.IO proxy
├── postcss.config.js                 CSS processing for Tailwind
├── test_tz.js                        Standalone date formatting examples
├── Dockerfile                        Builds Vue and packages it with Nginx
├── nginx.conf                        Serves Vue and forwards API and socket requests
└── vercel.json                       Opens direct links through the Vue router
```

</details>

### Backend · [backend/](backend/)

[run.py](backend/run.py) starts Flask, connects the database, creates missing tables and adds the first admin account. It also registers the API routes and Socket.IO events.

| Folder | What happens here |
| --- | --- |
| [app/](backend/app/) | [models.py](backend/app/models.py) defines the six database models. An application belongs to a student and a job. A placement points back to that application. |
| [app/routes/](backend/app/routes/) | The API checks the signed-in user, validates the request and changes the database. Each role has its own route file. Login and uploads have separate files. |
| [tests/](backend/tests/) | Tests create temporary accounts to check registration, duplicate applications and interview access. The optional browser test also checks incoming media. |

Two files outside the route handlers do much of the background work. [tasks.py](backend/app/tasks.py) defines what gets emailed. [celery_worker.py](backend/celery_worker.py) tells Celery when to send interview reminders, weekly job updates and monthly placement reports.

<details>
<summary><strong>Backend files</strong> — open the full file tree</summary>

```text
backend/
├── run.py                         Flask startup, database setup and first admin
├── config.py                      Database, cache, login, email and site settings
├── celery_worker.py               Redis connections and recurring task schedules
├── app/
│   ├── models.py                  Users, students, companies, jobs, applications and placements
│   ├── cache.py                   Shared Flask cache instance
│   ├── mail.py                    Shared Flask mail instance
│   ├── tasks.py                   Verification emails, reminders, reports and CSV exports
│   ├── socket_server.py           Verifies participants and forwards connection messages
│   └── routes/
│       ├── auth_routes.py         Registration, email codes, password and Google login
│       ├── admin_routes.py        Company approvals, job reviews and campus reports
│       ├── company_routes.py      Applicants, interview times, decisions and offer emails
│       ├── student_routes.py      Search, applications, profiles, placements and exports
│       └── upload_routes.py       Profile images and PDF resumes sent to Cloudinary
├── tests/
│   ├── test_registration.py       Email verification and failed registration cleanup
│   ├── test_applications.py       Application retries and duplicate submissions
│   ├── test_interview.py          Participant access, signaling and shared fixtures
│   ├── browser_interview.py       Starts a temporary site and creates two test users
│   └── browser_interview.cjs      Checks video and audio with two Chromium sessions
├── .env.sample                    Backend settings with empty credential fields
├── .dockerignore                  Keeps secrets and local files out of Docker builds
├── requirements.txt               Python dependencies
├── Dockerfile                     Builds the API image and starts Supervisor by default
├── gunicorn.conf.py               Web server port, threads, logging and worker count
└── supervisord.conf               Runs the API, worker and scheduler in one container
```

</details>

### Follow one application through the code

1. [StudentJobDetails.vue](frontend/src/views/student_views/StudentJobDetails.vue) sends `POST /api/student/job/<id>/apply`.
2. [apply_job](backend/app/routes/student_routes.py) checks the company, job approval and deadline. A unique student and job pair in [models.py](backend/app/models.py) prevents a second application.
3. The recruiter opens [CompanyApplicantDetails.vue](frontend/src/views/company_views/CompanyApplicantDetails.vue). [company_routes.py](backend/app/routes/company_routes.py) checks which changes are allowed and saves the interview time.
4. Both participants open [InterviewRoom.vue](frontend/src/views/InterviewRoom.vue). [socket_server.py](backend/app/socket_server.py) checks their identities. [interviewCall.js](frontend/src/services/interviewCall.js) sets up the audio and video.
5. When the recruiter marks the candidate as placed, the API creates a placement linked to the original application. It appears in [StudentPlacements.vue](frontend/src/views/student_views/StudentPlacements.vue).
## Getting Started

**For a first run, use Docker Compose.** It starts Vue, Flask, Redis, a Celery worker and the scheduler. You supply a PostgreSQL database. You can sign in as the first admin before setting up email, Google login, file uploads or a video relay.

### 1. Get the project

Install Docker with the Compose plugin and Git. Run these commands in Bash. If you already have the project, start in its root folder and skip the clone.

```sh
git clone https://github.com/MohdSayam/CareerBridge.git
cd CareerBridge
cp -n backend/.env.sample backend/.env
cp -n frontend/.env.sample frontend/.env
```

The copy commands keep existing files. **Check `DATABASE_URL` before starting.** The app creates tables and the first admin in that database. Use a new development database for local work.

### 2. Fill in the five required settings

Open `backend/.env` and edit these five lines. Leave the rest at their sample values for now.

| Setting | What to enter |
| --- | --- |
| `DATABASE_URL` | A PostgreSQL connection string, such as `postgresql://USER:PASSWORD@HOST:5432/careerbridge`. The host must be reachable from inside Docker. |
| `SECRET_KEY` | A new private random value for Flask |
| `JWT_SECRET_KEY` | A different random value for signing login tokens |
| `ADMIN_EMAIL` | The email address you’ll use for the first admin login |
| `ADMIN_PASSWORD` | A strong password for that admin account |

If you have OpenSSL, run `openssl rand -hex 32` twice. Use one result for each key. Keep both in `backend/.env`.

**Setting up PostgreSQL for the first time?** Create a development database with a PostgreSQL provider, open its connection settings and copy the full PostgreSQL URL into `DATABASE_URL`. Keep any SSL parameters at the end. The app creates the tables on startup.

For PostgreSQL running on your computer, use a host address the containers can reach. Inside the API container, `localhost` points back to the API container.

### 3. Start the app

```sh
docker compose --env-file frontend/.env up -d --build
docker compose ps
```

Open [CareerBridge](http://localhost/) and sign in with `ADMIN_EMAIL` and `ADMIN_PASSWORD`. The [API health page](http://localhost:5000/) should say **CareerBridge API is Running**.

- To inspect startup errors, run `docker compose logs --tail=80 backend`.
- To stop the local services, run `docker compose down`.
- After editing settings, repeat the start command. The first admin is created only once. Changing the password in the file won’t reset an existing account.

### 4. Set up the features you want to try

| Feature | What to configure |
| --- | --- |
| Email registration | Enter the SMTP settings below. Registration sends a verification code that expires after ten minutes. |
| Profile pictures and resumes | Set `CLOUDINARY_URL` in `backend/.env`. Resumes must be PDFs. |
| Google login | Use the same public client ID for `GOOGLE_CLIENT_ID` and `VITE_GOOGLE_CLIENT_ID`. Add the site origin to your Google client’s authorized JavaScript origins. Rebuild the frontend. |
| Video interviews | Use two browser profiles on localhost and allow camera and microphone access. For public calls use HTTPS. Add a TURN relay if the two networks prevent a direct connection. |

**Try the placement workflow.** Register a company, approve it as admin, then create a job and approve the posting. In another browser profile, register a student and apply. Return to the company dashboard, shortlist the student and schedule an interview. Open the scheduled interview from both accounts.

### Environment variables

[backend/.env.sample](backend/.env.sample) contains the server settings. [frontend/.env.sample](frontend/.env.sample) contains only public build settings. Keep credentials out of `VITE_*` variables.

<details>
<summary><strong>Backend settings</strong> — email, Redis, app URLs and optional services</summary>

Use these alongside the five required settings in step 2.

| Variable | Purpose |
| --- | --- |
| `APP_BASE_URL` | Frontend origin for emailed links. Use `http://localhost` for Compose, `http://localhost:5173` for Vite or your public HTTPS origin. Omit the trailing slash. |
| `FLASK_ENV` | Selects the Flask configuration. Compose runs the API in `production`. Use `development` only on a development machine. |
| `PORT`, `LOG_LEVEL` | Gunicorn port and logging level. Keep `5000` and `info` with the supplied Compose setup. |
| `REDIS_HOST`, `REDIS_PORT` | Redis cache host and port. The sample uses `localhost` and `6379`. Compose supplies the service name `redis`. |
| `CELERY_BROKER_URL` | Redis URL for queued jobs and the cache. Use `redis://localhost:6379/0` with local Redis outside Docker. |
| `CELERY_RESULT_BACKEND` | Redis URL for task results. Compose sets both Celery URLs to `redis://redis:6379/0`. |
| `MAIL_SERVER`, `MAIL_PORT` | SMTP hostname and port from your mail provider |
| `MAIL_USE_TLS`, `MAIL_USE_SSL` | Match the provider’s transport settings. The sample uses STARTTLS on port 587 with TLS enabled and SSL disabled. |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | SMTP login and password or SMTP key |
| `MAIL_DEFAULT_SENDER` | Sender address approved by the mail provider |
| `CLOUDINARY_URL` | Cloudinary connection URL for images and resumes |
| `GOOGLE_CLIENT_ID` | Public client ID used when Flask verifies Google sign-in |
| `TURN_URLS` | Comma-separated relay URLs, for example `turn:relay.example.org:3478?transport=udp` |
| `TURN_SHARED_SECRET` | Shared secret used by the backend and the relay to issue temporary credentials |

</details>

<details>
<summary><strong>Frontend settings</strong> — API address and Google login</summary>

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | Keep `/api` for Vite or Compose. With separate hosting, use the full backend URL ending in `/api`. |
| `VITE_GOOGLE_CLIENT_ID` | Public Google client ID. Leave empty when Google login is unused. |

Vite reads `frontend/.env` when it starts. Compose fixes the API path at `/api` and uses `--env-file frontend/.env` to pass the Google ID into the build. Rebuild after changing browser settings.

</details>

<details>
<summary><strong>Run without Docker</strong> — Python, Node.js, PostgreSQL and Redis</summary>

Use Python 3.11 or newer and Node.js 22.12 or newer. Start PostgreSQL and Redis first. Copy the samples from step 1 and set the required values from step 2. Use `APP_BASE_URL=http://localhost:5173`, `FLASK_ENV=development` and the local Redis URLs.

Start each block in its own terminal from the repository root. Start the API first so it can create the tables.

**API**

```sh
cd backend
python3 -m venv venv
. venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

**Worker for email and exports**

```sh
cd backend
. venv/bin/activate
python -m celery -A celery_worker.celery worker -l info
```

**Scheduler for recurring reminders and reports**

```sh
cd backend
. venv/bin/activate
python -m celery -A celery_worker.celery beat -l info
```

**Frontend**

```sh
cd frontend
npm ci
npm run dev
```

Open [the Vite site](http://localhost:5173/). Vite forwards `/api` and `/socket.io` to Flask on port 5000.

</details>

### Common setup problems

| Symptom | First thing to check |
| --- | --- |
| The admin password doesn’t work | The account may already exist in that database. The settings only seed the first account. |
| No verification code arrives | Check the sender and SMTP settings, then run `docker compose logs --tail=50 celery-worker`. |
| An emailed link opens the wrong site | Set `APP_BASE_URL` to the public frontend origin and recreate the services. |
| Port 80 is busy | Set `APP_BASE_URL=http://localhost:8080`, then run `FRONTEND_BIND=127.0.0.1:8080 docker compose --env-file frontend/.env up -d --build`. |
| The page loads but the interview won’t connect | Check camera permission, HTTPS and whether the host forwards `/socket.io/` to the API. |

### Tests

With Compose running, use `docker compose exec backend python -m unittest discover -s tests -v`. For the Python setup, run `(cd backend && venv/bin/python -m unittest discover -s tests -v)` from the repository root. The tests use temporary SQLite databases.

<details>
<summary><strong>Optional two-browser video test</strong></summary>

With the backend virtual environment installed, run these commands from the root. The test uses Playwright, two test accounts and simulated camera and microphone input.

```sh
(cd frontend && npm ci && VITE_API_BASE_URL=/api npm run build)
tools=$(mktemp -d)
npm install --prefix "$tools" playwright
"$tools/node_modules/.bin/playwright" install chromium
NODE_PATH="$tools/node_modules" backend/venv/bin/python backend/tests/browser_interview.py
```

It checks that each browser receives audio and video, including after a reload. To check the deployed relay, repeat the interview with two devices on different networks and inspect the selected connection in the browser’s WebRTC diagnostics.

</details>

## Deployment

### One server with Docker Compose and HTTPS

1. Point a domain at a server with Docker Compose. Make ports 80 and 443 available to Caddy. Stop the local Compose stack first if it’s using port 80 on that server.
2. On the server, repeat the setup with a separate production database and fresh credentials. Set `APP_BASE_URL=https://your-domain.example` in `backend/.env`. Keep `VITE_API_BASE_URL=/api`.
3. Replace the example domain below. Use the same two Compose files for future updates.

```sh
export INTERVIEW_DOMAIN=your-domain.example
export FRONTEND_BIND=127.0.0.1:8080
docker compose --env-file frontend/.env \
  -f docker-compose.yml -f docker-compose.https.yml up -d --build
```

`FRONTEND_BIND` leaves port 80 free for Caddy. Caddy serves the domain over HTTPS and forwards requests to Nginx. Open the domain, sign in and check an emailed link before inviting anyone.

### Separate frontend and backend hosting

- **Backend** — Deploy [backend/](backend/) with its Dockerfile on a host that supports long-running processes and WebSockets. Supply the backend settings, including PostgreSQL, both Redis URLs and the final frontend origin. The image starts Gunicorn, a worker and one scheduler with Supervisor.
- **Frontend** — Deploy [frontend/](frontend/) as a Vite project. Use `npm run build` and publish `dist/`. Set `VITE_API_BASE_URL=https://your-api.example/api` before building. The same backend origin must serve `/socket.io/` at its root.
- **Interviews** — Keep one backend instance and the configured single Gunicorn worker. The active participant list lives in that process. Check calls on two networks before relying on the deployment.

<details>
<summary><strong>Optional TURN relay for video interviews</strong></summary>

A TURN relay carries the call when the browsers can’t reach each other directly. Use a relay that supports shared-secret credentials. Set `TURN_URLS` and `TURN_SHARED_SECRET` on the backend, then restart it. The browser receives temporary credentials after the server checks the participants.

For a dedicated Linux machine with Coturn installed, review [setup_turn_server.sh](setup_turn_server.sh). It requires `TURN_HOST`, `TURN_LOCAL_IP`, `TURN_PUBLIC_IP` and a matching hexadecimal `TURN_SHARED_SECRET` of at least 64 characters. `TURN_GROUP` and `TURN_SERVICE` override the system defaults. The script backs up and replaces `/etc/turnserver.conf` and restarts Coturn. Run it only on the intended relay host. This script listens on port 3478 for TCP and UDP and uses UDP ports 49160–49260 for media. It does not configure TLS for the relay.

</details>

## Author

**Mohd Sayam**

I study Data Science and Applications at IIT Madras. I enjoy writing backend logic. Adding interviews to CareerBridge got me interested in how browsers connect across different networks.

[Portfolio](https://mohdsayam.github.io/) · [GitHub](https://github.com/MohdSayam) · [LinkedIn](https://www.linkedin.com/in/mohd-sayam-b29106322/)

MIT License

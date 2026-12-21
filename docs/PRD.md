# Nöbetçi PRD

Dec 19, 2026 · @cem

> This document was written while the product was called **Nöbetçi**; it has since been renamed **Kolla**. See [`brand.md`](brand.md).

## Summary

Nöbetçi watches the school’s camera footage, classifies dangerous incidents by severity and routes each incident to the right person within seconds. It also measures how quickly staff respond and reports incidents that are not handled to the district education directorate.

The product is a team project for the GDG Agentic Hackathon (theme: Education). This PRD defines what the team will build and what will remain a simulation.

Nöbetçi does not replace the security guard or the teacher, and it does not claim to prevent every attack. It is an early-warning and decision-support layer that buys seconds for a school management that cannot watch dozens of cameras at once; it cannot see a threat that is in a blind spot or concealed.

- **Critical incidents** (gun, knife, fight with injury) are reported to the security guard, the principal and the vice principals at the same time with an audible alarm; an emergency package is prepared for 112.
- **Medium-level incidents** (fight without injury) go to the nearest duty teacher; if there is no response, they escalate to the vice principal, then to the principal.
- **Low-level incidents** (possible bullying) accumulate in a case file for the school counselor.
- **Incidents left unanswered** become violation records in the report sent to the district directorate.

## Problem and evidence

Schools record every corridor and schoolyard on camera, but no one watches the footage while an incident is happening. Recordings are reviewed after harm has already occurred. This creates three gaps.

1. **No real-time detection.** A fight or a weapon is noticed only if an adult happens to be nearby.
2. **Bullying stays invisible.** Bullying is not a single moment but a recurring pattern; a single clip does not prove it, and no one connects the clips to each other.
3. **No accountability trail.** When an incident is ignored or handled late, nothing records it, so the district directorate learns about the situation only from complaints or the press.

The figures below are taken from the search-result summaries of the linked pages. The team did not open the full text of the reports; every figure must be verified before the presentation.

| Indicator | Figure | Source |
| --- | --- | --- |
| Bullying, school safety and sense of belonging | Worsened in PISA 2022 compared with 2018, according to a statement by the Minister of National Education | [Bianet](https://bianet.org/haber/bakan-tekin-pisa-yi-degerlendirdi-turkiye-uc-alanda-siralamasini-yukseltti-289188) |
| Principals who regard school discipline as a source of stress | 63% | [OECD TALIS 2024, principals](https://www.oecd.org/en/publications/the-value-of-school-principals-in-talis-2024_8359283e-en/turkiye_ee19e264-en.html) |
| Counseling capacity | About 450 students per school counselor; a figure with no official source | [Posta](https://www.posta.com.tr/egitim-kariyer/450-ogrenciye-1-rehber-bu-yuk-nasil-hafifler-2988329) |
| Probable depression among high school students | 33% in a study of 680 students in a single district (2017-2018) | [DergiPark](https://dergipark.org.tr/tr/download/article-file/5698153) |

Open question: no national figure on violent incidents in schools was found. The presentation either needs such a figure or must state that none has been published.

## Goals, non-goals and success metrics

**Goals**

- Detect a critical incident and notify the relevant people in under 10 seconds from the moment it appears on camera.
- Send each incident only to the role relevant to its severity, so that 112 and management are not tied up unnecessarily.
- Turn recurring low-level observations into a case file for the school counselor without identifying any student.
- Record response times and escalate incidents left unanswered all the way up to the district directorate.

**Non-goals**

- Face recognition or tracking of named students.
- Continuous footage retention. Only the blurred evidence frame of a confirmed incident is kept.
- Disciplinary decisions. The agent reports; humans decide.
- Actually calling 112. The report is prepared; the sending step is simulated or left to a human.
- Detecting misconduct by school management other than responding late, or not at all, to a reported incident.

**Success metrics**

| Metric | Target |
| --- | --- |
| Time from a critical incident appearing on camera to the alert arriving | Under 10 seconds |
| Critical incidents missed in the re-enactment test set | 0 |
| False critical alarms in the re-enactment test set | 0 |
| Medium-level incidents claimed by the duty teacher within 3 minutes | 90% |
| Case files the school counselor finds valid | 60% or more |
| Critical incidents claimed by security or management within 30 seconds | 100% |

The re-enactment test set consists of footage the team shoots itself. How many clips it will contain is an open question.

## Users and personas

Nöbetçi has seven actors: four roles that respond to incidents at the school, 112, which handles the emergency call outside the school, and two roles that work after the incident.

| Persona | Role | Task at the time of the incident | Screen used |
| --- | --- | --- | --- |
| Kemal Aksoy | Security guard | First physical response to a critical incident; initiates the 112 call | Security screen (entrance booth, audible alarm) |
| Murat Kaya | Duty teacher | First person to go to the scene of a medium-level incident | Staff channel on their phone |
| Zeynep Arslan | Vice principal | Takes over if the duty teacher does not respond; acts for the principal when the principal is absent | Management dashboard and staff channel |
| Ayşe Demir | Principal | In command during a critical incident; ultimately responsible for every incident | Management dashboard |
| 112 call taker | Emergency call center | Receives the report and dispatches teams | Does not log in to the system; receives the emergency package |
| Selin Aydın | School counselor | No task at the time of the incident; reviews bullying files afterwards | Counseling screen |
| Hakan Yıldız | District education official | No task at the time of the incident; monitors schools’ response performance | District screen |

### Kemal Aksoy, security guard

- **Context:** Sits in the entrance booth with dozens of camera feeds in front of him and cannot look at all of them at once. While dealing with people coming and going, he misses the incident in the corridor.
- **Need:** To know instantly which camera to look at; to learn the type and location of the threat before reaching the scene.
- **What the product gives him:** In a critical incident, an audible alarm, the relevant camera’s feed full screen, the location and the threat type. One button for “I’m responding” (*müdahale ediyorum*) and one button to initiate the 112 call.
- **Responsibility:** Claims a critical alert within 30 seconds.
- **Caveat:** Not every school has a security guard. If there is none, the on-duty vice principal takes on this role.

### Murat Kaya, duty teacher

- **Context:** During break he is on corridor or schoolyard duty with only his phone. While at one spot he cannot see an incident at another.
- **Need:** To be directed to the right place while the incident is ongoing; to know in advance what he will face.
- **What the product gives him:** A message in the staff channel containing the location, incident type and an image frame. A one-tap “I’m on it” (*ilgileniyorum*) reply and, after the incident, a “Resolved” (*çözüldü*) reply.
- **Responsibility:** Claims a medium-level incident within 3 minutes.
- **Caveat:** In a critical incident he is not directed toward the armed person; only a “Move students away” (*öğrencileri uzaklaştırın*) warning is posted to the channel.

### Zeynep Arslan, vice principal

- **Context:** Responsible for discipline and duty rosters; during the day she is in her office or in the corridors. A school may have more than one vice principal.
- **Need:** Not to miss incidents the duty teacher could not reach; to see which incident is with whom.
- **What the product gives her:** A list of open incidents, escalation notifications for unclaimed incidents, duty roster management, closing incidents.
- **Responsibility:** Claims an incident escalated to her within 2 minutes. If the principal is not at the school, she stands in for the principal in a critical incident.

### Ayşe Demir, principal

- **Context:** Legally responsible for everything that happens at the school, but most of her day is spent in meetings and paperwork. She often learns about incidents after the fact.
- **Need:** To learn about serious incidents immediately, to see that no incident is left without an owner, and to be able to account to the district when necessary.
- **What the product gives her:** Critical alerts, a live incident feed, the agent decision trace, a weekly report, a heat map by place and time.
- **Responsibility:** She is the last link in the chain. An incident that escalates all the way to the principal and still goes unanswered lands in the district report as a violation.

### 112 call taker

- **Context:** Does not know the school, does not see the incident and must decide within seconds which team to send. Gets incomplete information from a panicked caller.
- **Need:** A short, verifiable and standard report: where, what is happening, how many people, whether anyone is injured, whom to contact.
- **What the product gives them:** The emergency package. They do not log in to the system; the authorized person who calls relays the package.
- **Demo equivalent:** A 112 console labeled “Simulation Mode” (*Simülasyon Modu*).

Contents of the emergency package:

| Field | Example |
| --- | --- |
| School name and full address | Örnek Ortaokulu, full address |
| Location inside the building | Block B, 2nd floor, east corridor |
| Threat type | Cutting tool detected |
| Number of people | 4 people in the frame, 1 person on the floor |
| Injury | Visible injury present |
| Time | 13:45:12 |
| Evidence | Image frame with faces blurred |
| Contact | Name and phone number of the authorized caller |
| Update | Short notes added as the scene changes |

### Selin Aydın, school counselor

- **Context:** Looks after hundreds of students on her own. She usually learns about bullying when the victim or a parent complains, that is, late.
- **Need:** To see early signs without watching footage all day; to know where and when it concentrates.
- **What the product gives her:** Case files with timelines built from recurring observations, a weekly preventive report.
- **Responsibility:** Marks each file as “valid” (*geçerli*) or “unfounded” (*asılsız*); this decision tunes the system’s threshold.

### Hakan Yıldız, district education official

- **Context:** Responsible for dozens of schools and hears about a problem at a school only when there is a complaint or a news story.
- **Need:** To compare schools by the same measure; to spot a management that does not respond early.
- **What the product gives him:** Per-school incident counts, average response time and violation records. He does not see footage.

Students and parents are not users but affected parties. They do not log in to the system; the privacy section defines what the system may keep about them.

## Severity model and routing rules

Every incident receives one of three levels; this level alone determines whom to notify and in what order.

| Level | Triggers | Notified first | Delivery | Escalation |
| --- | --- | --- | --- | --- |
| Critical | Knife, firearm or other dangerous tool; fight with visible injury | Security guard, principal and vice principals at the same time; emergency package for 112 | Audible alarm and full-screen alert. In the demo the package lands in the 112 console labeled “Simulation Mode”; in real use an authorized person initiates the 112 call with one button | If no one claims it within 30 seconds, the alarm repeats and all of management is phoned; the agent keeps watching the scene and updates the package |
| Medium | Fight or scuffle without injury | The duty teacher nearest the scene | Instant message in the staff channel with location and image frame | If not claimed within 3 minutes, to the vice principal; after 2 more minutes, to the principal; if an injury is seen, to Critical |
| Low | Possible bullying: a student being surrounded, a student whose belongings are taken, repeated pushing | School counselor | Not instant; added to a case file | A file is opened when repetitions in the same place and time slot exceed the threshold |

**Who sees what at the time of the incident**

| Role | Critical | Medium | Low |
| --- | --- | --- | --- |
| Security guard | Audible alarm, camera full screen, 112 button | Informational notification | No notification |
| Duty teacher | “Move students away” warning | Task message with location and frame | No notification |
| Vice principal | Full-screen alert, 112 button | Only if escalated | No notification |
| Principal | Full-screen alert, 112 button | Only on the second escalation | No notification |
| 112 | Emergency package | No notification | No notification |
| School counselor | Summary after the incident is closed | Summary after the incident is closed | Case file |
| District official | In the weekly report | In the weekly report | Does not see |

**Rules**

- The agent must write a one-sentence justification for every level it assigns.
- A critical alert requires two signals: the object or injury detector, and the vision model’s confirmation on the clip.
- Before assigning a level, the agent verifies the context: the location’s class schedule, the location’s history, the preceding and following frames.
- The authority to initiate the 112 call lies with the security guard, the vice principals and the principal. When one of them initiates it, “112 called” (*112 arandı*) appears on the others’ screens; the call is not made a second time.
- If the school has no security guard, or the guard is not at their post at that moment, the role passes to the on-duty vice principal.
- Low-level incidents on their own do not send notifications to management or 112.
- The school counselor’s decision on a case file (valid or unfounded) tunes the threshold for that location.
- Every step that exceeds its response time is recorded against the person responsible for that step. An incident still unanswered at the end of the chain appears in the district report as a violation by the school management.

The times (30 seconds, 3 minutes, 2 minutes) are proposals; they must be validated with school management.

## Functional requirements

P0 is mandatory for a working product, P1 completes the concept, P2 is optional.

| No | Component | Requirement | Priority |
| --- | --- | --- | --- |
| F1 | Camera input | Accepts the browser camera and uploaded short video files; each camera has a named location | P0 |
| F2 | Pre-filter | Scans frames with a lightweight detector for weapons, a person lying on the floor, crowding and sudden movement; forwards only suspicious moments | P0 |
| F3 | Face blurring | Detects and blurs faces on the server before a frame goes to the cloud model; the model never sees a face | P0 |
| F4 | Incident agent | Sends the blurred short clip to the vision model, calls context tools, assigns a level and a one-sentence justification | P0 |
| F5 | Context verification | Before deciding, the agent checks the location’s class schedule, the location’s incident history and the preceding and following frames; if it is not a threat, records it as “suppressed” (*bastırıldı*) | P0 |
| F6 | Routing | Calls the right tool for the level and role: security and management alarm, emergency package, duty teacher message or case file note | P0 |
| F7 | Emergency package | Produces a package containing the school address, location inside the building, threat type, number of people, injury, time, evidence frame and contact details; sends it via webhook to the 112 console labeled “Simulation Mode” | P0 |
| F8 | Security screen | Sounds an audible alarm in a critical incident and opens the relevant camera full screen; offers “I’m responding” and initiate-112-call buttons | P0 |
| F9 | Staff channel | Sends a medium-level incident to the duty teacher with location and frame; accepts “I’m on it” and “Resolved” replies. In a critical incident, sends a “Move students away” warning | P0 |
| F10 | Incident log | Stores each incident with level, justification, location, time, the person who claimed it, the duration of each step and status; suppressed alarms are kept as text only | P0 |
| F11 | Management dashboard | For the principal and vice principals: live feed, open incidents, who claimed what, 112 button, closing action and weekly report | P0 |
| F12 | Agent decision trace | Shows live in the interface the tools the agent calls and its justification at each step | P0 |
| F13 | Audit agent and escalation chain | Monitors response times; escalates an unclaimed incident from the duty teacher to the vice principal, and from there to the principal; opens a violation record for each step exceeded | P1 |
| F14 | 112 call status | When one of the authorized people initiates the 112 call, shows “112 called” on the other screens and blocks a second call | P0 |
| F15 | District report | Per-school incident counts, average response time and violations; contains no footage | P1 |
| F16 | Pattern agent | Groups low-level observations by place and time slot; opens a case file for the school counselor when the threshold is exceeded | P1 |
| F17 | School counselor screen | Case files with timelines; marking as valid or unfounded | P1 |
| F18 | Counseling weekly report | Shows in which corridor and during which break tension clusters, suggests a preventive pedagogical step | P1 |
| F19 | Duty roster | The vice principal enters duty locations and times; the agent finds the duty teacher nearest the scene from here | P1 |
| F20 | Stand-in rule | If the security guard or principal is not present, hands their role to the on-duty vice principal | P2 |
| F21 | Heat map | Shows incidents by location and time | P2 |
| F22 | Live report update | Updates the emergency package if the scene changes while a critical incident is open | P2 |
| F23 | RTSP camera stream | Connects to the live stream of real IP cameras | P2 |

**Roles and access**

- The security guard logs in to the security screen, the principal and vice principals to the management dashboard, the school counselor to the counseling screen, the district official to the district screen.
- The duty teacher does not log in; they reply from their phone to the message in the staff channel.
- The 112 console requires no login and exists for simulation purposes only.
- Only security, management and the duty teacher who claimed the incident see the image frame; the district official sees only the numbers.
- Ready-made test accounts for each role are listed in the README for the jury.

## Agent architecture

![Three agents share a single incident log](agent-mimarisi.png)

The Incident agent responds to each incident the moment it happens. The Audit and Pattern agents work afterwards over the shared log, each on its own schedule.

| Agent | When it runs | What it decides | Tools |
| --- | --- | --- | --- |
| Incident agent | When the pre-filter flags a clip | What is happening, whether it is a real threat, which level it is, which role to notify | `describe_clip`, `get_zone_schedule`, `get_location_history`, `verify_multi_frame`, `alert_security_and_management`, `dispatch_emergency_package`, `find_duty_teacher`, `notify_duty_teacher`, `log_incident` |
| Audit agent | Continuously, over open incidents | Whether the response time has run out and whether to escalate to the next person in the chain | `get_open_incidents`, `escalate_to_next`, `open_violation`, `build_report` |
| Pattern agent | At set intervals, over low-level observations | Whether repetitions in the same place and time slot count as possible bullying and which preventive step to suggest | `get_observations`, `open_case_file`, `add_to_case_file`, `adjust_threshold`, `build_counselor_report` |

**Why an agent is needed**

- The Incident agent chooses among tools based on what it sees and re-checks the scene while a critical incident is open.
- The Audit agent keeps state over time: it waits, re-checks and escalates on its own.
- The Pattern agent reasons over memory spanning days and changes its own threshold based on the school counselor’s feedback.

**Context verification example**

The pre-filter flags a student holding scissors. The agent calls three tools in turn:

1. `get_zone_schedule`: the location is the art workshop and it is during class time.
2. `get_location_history`: no incidents at this location this week.
3. `verify_multi_frame`: no one is running away in the preceding and following frames; the students are working at a table.

The result is “threat suppressed”, no one is notified and the decision trace appears in the dashboard.

**Memory**

- Incident log: every incident, its level, justification, responder and status.
- Observation store: low-level incidents keyed by location and time slot.
- Feedback store: school counselor decisions and false-alarm flags; the agents read these before making a decision.

## Privacy, security and legal constraints

The system processes images of children; that is why data governance is a product requirement, not something added later.

- **No identification.** There is no face recognition and no per-student profile. The system does not know who is who; it only performs anonymous action and object analysis. Bullying patterns are kept by place and time slot.
- **Faces are blurred before reaching the model.** Before frames are sent to the cloud model, they are blurred on the server with a lightweight face detector (OpenCV or MediaPipe). Blurring does not fully hide identity; clothing and body are still visible.
- **Minimal retention.** If there is no threat, the frame is deleted from memory and only an anonymous text record remains in the database (example: Corridor-2, 13:45, false alarm, suppressed). For confirmed incidents, only the blurred evidence frame is stored. The retention period is an open question.
- **A consent form is not the solution.** Having parents sign a form does not make the system lawful: consent tied to school enrollment is not considered freely given, and if the purpose can be achieved without identification, face recognition is disproportionate.
- **Cross-border transfer.** Sending student images to a model provider abroad is subject to the cross-border transfer rules of KVKK (Türkiye’s personal data protection law). Real use requires a local model or an appropriate transfer mechanism.
- **No real footage in development.** The team uses scenes it re-enacts itself and fictional videos (film, TV series, stock). Real school cameras require informing the school and parents, and a legal basis.
- **Humans decide.** The agent does not apply disciplinary action to anyone. Staff close incidents, and the school counselor reviews every case file.
- **Emergency line.** 112 has no open interface for automated reports, and a false report is a crime. The product prepares the emergency package; in real use an authorized person initiates the call with one button, or the process runs through a licensed alarm monitoring center.
- **Secrets.** API keys, tokens and server passwords are kept in a `.env` file that is listed in `.gitignore`.
- **A privacy notice is necessary but not sufficient.** Parents must be informed (KVKK Article 10), but a signed privacy notice only proves that they were informed; on its own it does not make the processing lawful.
- **Right to object to automated decisions.** A person may object to an outcome against them that results solely from automated analysis (KVKK Article 11). That is why the agent only warns; a human reaches every conclusion about a student and an objection procedure is defined.
- **Bullying files are in practice linked to individuals.** Even though the system keeps no identities, the school counselor recognizes the child in the footage. Only the school counselor can access the files, files are kept for a limited period and those found unfounded are deleted.
- **A public school needs ministry permission.** A school cannot install this system on its own decision; a pilot requires a protocol with the Ministry of National Education or the provincial education directorate.

No legal review has been carried out under the Personal Data Protection Law (KVKK). It is mandatory before any use with real students.

## Hackathon submission

The jury scores the product running live on the team’s server, the public repo, and a 5-minute demo plus a 3-minute Q&A. Coding starts after 11:00 on event day and is frozen at 19:00.

**Proposed technology stack**

| Layer | Choice | Rationale |
| --- | --- | --- |
| Frontend | React and Vite | Security, management, counseling, district and 112 console screens; live feed over WebSocket |
| Backend | Python and FastAPI | Same language as the video and detection libraries |
| Pre-filter | OpenCV and YOLO-World | Runs on CPU on sampled frames |
| Vision model | Gemini API free tier; Moondream on Ollama as fallback | Free; the limit is sufficient because it is called only at suspicious moments |
| Database | PostgreSQL | Incidents, case files, violations, users |
| Messaging | Telegram bot first; WhatsApp via the Twilio sandbox if time allows | Telegram requires no approval |
| Deploy | Docker Compose behind Nginx on the team server | Matches the README template |
| Face blurring | MediaPipe or OpenCV face detector | Runs on the server; applied before the frame goes to the cloud |

**Free vision models**

Monitoring and interpretation are two separate layers. The monitoring layer runs locally on the server and has no limit; the interpretation layer is called only when the pre-filter is suspicious.

| Layer | Model | What it does | Cost and limit | Note |
| --- | --- | --- | --- | --- |
| Monitoring | YOLO-World | Searches for objects with words such as “knife”, “gun”, “person lying on the floor” without training | Free, unlimited, local | Primary pre-filter |
| Monitoring | YOLO (Ultralytics) and Roboflow Universe models | Person and knife detection; pre-trained models for guns and fights | Free, unlimited, local | AGPL-licensed; noted in the README |
| Monitoring | MediaPipe Pose | Extracts a skeleton; falls and scuffles are caught with rules | Free, unlimited, local | Optional additional signal |
| Interpretation | Gemini API free tier | Interprets the short clip, produces a level and justification | Free; requests limited per minute and per day | Current limit must be verified in Google AI Studio |
| Interpretation | Groq free tier | Same job, very fast response | Free; daily limit inconsistent across sources | Limit must be verified in the Groq console |
| Interpretation | Moondream, SmolVLM or Qwen-VL on Ollama | Same job, fully local | Free, unlimited | Can take several seconds per frame on a server without a graphics card |
| Interpretation | Sponsor’s LLM key | Same job | Provided at the event | Image support not verified |

Local models do not take footage outside the school network; this makes them preferable from a privacy standpoint.

**Demo scenario**

1. The screen is split in two: on the left the raw camera feed, on the right the face-blurred frame that goes to the model.
2. A team member walks into the camera view holding scissors. The agent decision trace streams in the dashboard and the result is “threat suppressed”.
3. The same member enters threateningly with a prop knife. The audible alarm sounds on the security screen, a full-screen alert opens on the management dashboard, and the emergency package appears in the 112 console labeled “Simulation Mode”. The member playing security says “I’m responding” and presses the 112 button; “112 called” appears on the management dashboard.
4. Two members act out a scuffle. A task message lands on the phone of the member playing the duty teacher, who claims the incident.
5. A second scuffle is left unanswered. The incident escalates first to the vice principal, then to the principal; when it still goes unanswered, the violation appears on the district screen. In the demo the times are reduced to seconds, and this is stated on that screen.
6. Pre-loaded re-enactment recordings show a school counselor case file for one corridor and the weekly preventive report.

**Demo input options**

There are three ways to get the scene to the camera; all three are kept ready.

| Method | How | Strength | Weakness | Use |
| --- | --- | --- | --- | --- |
| Live re-enactment | Team members act out the scene in front of the camera | Most convincing; its real-time nature is beyond dispute | Scenes are limited; a real fight or weapon cannot be shown | Scissors, prop knife and scuffle steps |
| Phone to camera | A video played on a phone is held up to the computer camera | Shows scenes that cannot be re-enacted, such as a school corridor, a crowd, a realistic fight; the system still processes the live camera stream | Screen glare and the small image weaken detection; because faces are small, blurring may miss them | For additional scenes; with videos tested in advance |
| Video upload | The same video file is uploaded directly to the system | Full image quality; gives the same result every time | Does not give the impression of a live camera | Backup if the phone method fails on stage |

Rules for the phone-to-camera method:

- Only fictional footage is used: a film or TV series scene, stock video or the team’s own footage. Footage of a real school incident or of real children is not used; otherwise the commitment in the privacy section is broken.
- The source of every video used is stated in the README.
- Phone brightness is at maximum, screen lock is off, and the phone is held steady and close enough to fill the camera.
- Every video is tested in advance with the presentation computer’s camera; a video that is not detected consistently is not included in the demo.
- The jury is told clearly that the method is a simulation.

**Jury criteria**

| Criterion | Points | What earns the points here |
| --- | --- | --- |
| Working product | 25 | Demo steps 1-4 run live on the server with the P0 requirements; step 5 is added once the Audit agent (P1) is complete |
| Infrastructure, deploy, security | 15 | Deploy with Compose, role-based login, secrets in `.env` |
| Code quality and agent architecture | 15 | Three agents with separate tools and shared memory |
| User experience | 15 | A single, clear screen for each role |
| Innovation and educational impact | 15 | Early warning for counseling and an accountability chain |
| Presentation and Q&A | 15 | Prepared answers to privacy questions |

**Submission checklist**

- [ ] Public GitHub repo with the README template filled in
- [ ] Live URL on the team subdomain, reachable until the presentations are over
- [ ] Test accounts for the security guard, principal, vice principal, school counselor and district official
- [ ] The “Known Limitations” (*Bilinen Kısıtlar*) section states that the 112 dispatch is simulated and the recordings are re-enactments
- [ ] Architecture flow in the README

## Risks and open questions

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Free-tier limit runs out during the demo | The Incident agent cannot run | A second provider key is kept ready; the last fallback is local Moondream |
| Play or sport mistaken for a fight | False alarms erode trust | Two-signal rule for the Critical level; negative example clips in the test set |
| The jury questions the fit with the theme | Educational impact score drops | The narrative opens not with security but with the story of early warning for counseling |
| Privacy objections in the Q&A | Presentation score drops | No identification, minimal retention, re-enactment footage only |
| Vision model latency | Alerts arrive late | The pre-filter decides when to call the model; clips are kept to a few seconds |
| Messaging integration not working on the day | The task message does not reach the duty teacher | The task message also appears on the management dashboard; the vice principal takes over the incident |
| Bullying cannot be shown from a single clip | The pattern feature looks empty in the demo | Re-enactment observations spread over several simulated days are pre-loaded |
| Concealed weapon or camera blind spot | The jury asks “does it catch every attack?” | The product is presented as an early-warning and decision-support layer; full protection is not claimed |
| Face blurring misses a face | An unblurred face goes to the cloud | In a frame where no face is found, the upper part of the person box is blurred; only team members appear in the demo |
| The school has no security guard, or the guard is not at their post | No one sees the critical alarm | The alarm also goes to the principal and vice principals at the same time; if not claimed within 30 seconds, management is phoned |
| Several authorized people call 112 at the same time | The emergency line is tied up unnecessarily | After the first call, “112 called” appears on all screens and the button is locked |
| A video held up from a phone to the camera is not detected | The demo scene is wasted | Videos are tested in advance with the presentation computer; the same file is kept as a backup via upload |

**Open questions**

- What are the CPU, memory and graphics card specs of the team server? This determines how fast local models run.
- How many re-enactment clips will the test set consist of, and who will shoot them?
- Are the proposed response times (30 seconds for critical, 3 and 2 minutes for medium) realistic according to school management?
- How long will incident records be kept?
- Is there a published national figure on violent incidents in schools that can be cited?
- What are the current request limits of the Gemini and Groq free tiers?
- In schools without a security guard, who will be the first recipient of the critical alert?
- Which service will be used for the step of phoning management in a critical incident?

# AccessFlow test report

Date: 16 December 2026. The application was not rebuilt from scratch for this pass. Fixes below were made on the existing frontend and left the API, database, and route engine in place.

## Passed

Backend, `python -m pytest` from `backend`: **21 passed**, 1 Starlette deprecation warning.

Covered by those tests:

- Registration, login, bad credentials, short password, duplicate email, expired token.
- Role checks: a user cannot call admin analytics; a user cannot read another person’s journey.
- Institution search, sample labeling, and an unknown toilet that is not reported as accessible.
- Profile save, including step-free forcing stairs to be mandatory.
- Step-free hospital registration excludes stairs.
- A shorter-route preference uses the stair cut and a lower distance.
- An unavailable elevator drops the consultation route onto the verified ramp.
- Laboratory with the elevator down returns no verified route, and creating that journey is rejected.
- A profile change changes the next generated journey.
- An unknown waiting area downgrades a route to verified-with-unknowns.
- Bank “Open an account” stays step-free. Government “Certificate request” uses the elevator when that is the verified step-free path.
- Invalid, inactive, wrong-institution, out-of-journey, and duplicate checkpoint scans.
- Manual progress confirmation. QR image download is admin-only.
- Assistance duplicate is rejected. Staff can accept and resolve. A user cannot patch a request.
- A staff facility report does not change an active journey. Staff cannot verify. Admin verification flags the consultation journey, leaves a completed pharmacy journey alone, and offers the ramp. Accepting the ramp persists. Restoring the elevator does not silently undo the accepted ramp. A laboratory with no alternative does not invent a route.

Frontend production build: `npm run build` succeeds. The bundle is split into app, vendor, charts, and the QR scanner chunk.

Browser walkthrough against the running API:

- Landing loads the three fictional institutions from the API.
- Maya signs in, plans a hospital consultation, sees an 88 metre verified step-free route that uses the elevator, and starts it.
- Camera permission fails in this browser and the manual code field is shown. `NOT-A-CODE` is rejected. `HOSP-REG` is recognized and refused as the current stop.
- “I have arrived” moves progress to 1 of 8 and that progress is still there after signing out and back in.
- Maya’s assistance request appears on Samuel’s desk. He accepts it with a reply.
- Samuel reports Elevator Bank A unavailable. The verified status stays Available until Priya verifies it.
- Maya’s journey then shows “Route update required” and a 114 metre ramp alternative. Accepting it returns the journey to in progress.
- Both the assistance reply and the disruption are in Maya’s notifications.
- A signed-in user who opens `/admin` sees a role message instead of the studio.
- Admin analytics show database counts: 3 people, 3 institutions, 2 journeys, 1 completed, 1 report waiting before verification.
- At 390px the user home uses a menu button and a bottom bar, not a crushed sidebar.
- axe-core 4.10.3 reported no violations on the user dashboard and the live journey at a 390px mobile viewport.

## Failed, then fixed

- Accepting a reroute deleted journey steps that progress rows still referenced. Progress rows are cleared of that step id before the delete. The disruption test covers this.
- The journey timeline called its icon component as a plain function, so generating a route blanked the page. It is rendered as a component.
- The staff facility page read buildings from the institution list, which does not include them, and it opened the alphabetically first institution instead of the staff member’s hospital. It now loads the staff institution and that institution’s buildings.
- Upcoming journey steps were labeled “Pending verification.” That phrase is now only used for unverified facility reports. Steps ahead are “Upcoming.”
- Report buttons all had the same accessible name. Each is named with the facility.
- Timestamps without a timezone were shown as if they were local. They are treated as UTC, which is how the API stores them.
- The landing page briefly said no sample places were loaded before the request returned. It now says the places are loading.

## Not run

- Lighthouse was not installed in this environment. axe-core was used on the two screens above, not on every route.
- A physical camera scan was not possible here. The scanner reports the permission failure and the manual code path was used. Backend tests cover valid, invalid, inactive, and mismatched codes.
- The app is not deployed. Deployment files are in the repo; there is no public URL yet.

## Remaining limitations

- Institutions, floors, and connections are fictional sample data. The product does not claim a real building is accessible.
- A QR scan proves a code was entered or read. It is not indoor positioning.
- Speech synthesis depends on the browser. Text instructions remain either way.
- Production SQLite needs the persistent disk in `render.yaml`. An ephemeral host disk will lose the database on restart.
- On dense floors, map labels can sit close together. The text route list is the accessible equivalent.
- Demo passwords are development credentials. Replace `SECRET_KEY` and `DEMO_PASSWORD` before any public deployment, and set `AUTO_SEED=0` after the first boot if you do not want the sample graph recreated into an empty database.

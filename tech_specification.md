Phase 3 --- Technical architecture and implementation requirements
Project: Educational voting-method experiment using the 2027 French
presidential election as its context
Document status: Phase 3 technical baseline, agreed decisions and
implementation requirements
Language: The public website must support French (default) and
English from launch.
Hosting preference: OVHcloud, with infrastructure and primary data
storage in France.

This document defines the technical baseline for the developer
specification. It supplements the Phase 2 functional and editorial
reference; it does not replace it.
1. Executive technical decision
Build a modular monolithic web application:
- Backend: Python with Django.
- Database: PostgreSQL.
- Frontend: Django server-rendered templates, semantic HTML,
  responsive CSS and limited JavaScript.
- Optional interaction enhancement: HTMX where it materially
  improves the experience; it is not a requirement.
- Counting engine: independent, deterministic Python modules with
  their own test suite.
- Deployment: Docker containers on OVHcloud Public Cloud in
  France.
- Database hosting: preferably OVHcloud Managed PostgreSQL in a
  French region, subject to confirming the selected service tier,
  networking, backup and contractual details.
- Email: a transactional email service for the single optional
  publication notification.
- Source control and delivery: Git, automated tests and a
  controlled deployment pipeline.
Do not introduce microservices, Kubernetes, Redis, a separate frontend
application or a complex API architecture at the outset. The application
is expected to have modest traffic and does not need those operational
costs and dependencies.

The application should be split into well-defined Django apps and Python
packages, but deployed as one application.
2. Technology baseline
  Area                    Selected approach       Requirements
  Language                Python                  Use a currently
supported Python
release compatible with
the selected Django
version. Pin
dependencies.

  Web framework           Django                  Use a supported
release; prefer an LTS
release when available
and compatible with the
project schedule.

  Database                PostgreSQL              Use a currently
supported major
release. Use migrations
and database
constraints.

  Frontend                Django templates, HTML, Responsive, accessible,
CSS                     progressively enhanced.

  JavaScript              Minimal vanilla         Use only for
JavaScript              interactions that need
it. HTMX may be added
selectively.

  Counting                Pure Python modules     No database or HTTP
dependencies inside the
counting algorithms.

  Tests                   pytest, pytest-django,  Unit, integration,
Hypothesis              reference,
property-based and
regression tests.

  Charts                  Chart.js, only if       Charts must state their
required                denominators and units.

  Containerisation        Docker                  Reproducible
development, test and
production
environments.

  Web server              Gunicorn behind a       TLS termination, static
reverse proxy           assets and secure
headers.

  Static assets           Django static           No user-uploaded files
collection, served by   are required for the
the web server or       initial product.
object storage          

  Email                   Transactional email     One-off notification
provider                only; no newsletter or
marketing workflow.
Version control         Git                     Protected main branch,
reviewed changes and
tagged releases.
Django version policy
Do not hard-code an obsolete framework version into the specification.
At implementation start:
1. Check the official Django supported-version table.
2. Select a supported LTS release if one is available and compatible
   with the deployment schedule.
3. Otherwise select a supported stable release with an explicit upgrade
   plan.
4. Pin the exact patch version in the dependency lock file.
5. Apply security updates promptly and test upgrades before production.
The official Django release information should be checked again when
implementation begins: https://www.djangoproject.com/download/
3. Application structure
Suggested repository structure:
voting-experiment/
├── config/                 # Django settings, URLs, ASGI/WSGI
├── apps/
│   ├── periods/            # Voting periods and publication lifecycle
│   ├── candidates/         # Canonical candidates and period snapshots
│   ├── participants/       # Pseudonymous participant sessions
│   ├── ballots/            # Ballot submission and validation
│   ├── counting/           # Counting algorithms and result adapters
│   ├── results/            # Calculation runs and result presentation
│   ├── demographics/       # Unlinked optional demographic responses
│   ├── notifications/      # Separate one-off email notifications
│   └── audit/              # Administrative audit history
├── templates/
│   ├── fr/
│   └── en/
├── static/
├── tests/
├── docs/
├── Dockerfile
├── compose.yaml             # Local development only
├── pyproject.toml
└── README.md
The exact Django app boundaries can be adjusted during implementation,
but the separation of ballot collection, counting, results, demographics
and email data is mandatory.
Application layers
1. Presentation: templates, forms, accessibility and language
   selection.
2. Application services: voting-period lifecycle, ballot
   submission, validation and publication.
3. Domain/counting layer: pure functions implementing the voting
   rules.
4. Persistence: Django models and PostgreSQL.
5. Infrastructure: email provider, hosting, backups, logs and
   deployment.
Counting modules must not import Django models or query the database.
The application service retrieves and validates the input, passes a
stable representation to the counting module, and stores the result of
the calculation.
4. Database design
Use PostgreSQL as the authoritative data store. All timestamps are
stored in UTC and converted to the visitor's language/time-zone
presentation where needed.

The schema below is logical: exact SQL types, indexes and Django model
names are settled during implementation. The constraints and separation
rules are requirements.
4.1 voting_period
One record represents one independently configured voting period.
  Field                                 Purpose
  id                                  Primary key, UUID preferred

  slug                                Unique public identifier

  title                               Period title

  status                              Draft, scheduled, open, closed,
archived

  starts_at, ends_at                Period dates

  first_round_threshold               Minimum valid first-round ballots
required before the second round
can be opened

  alternative_publication_threshold   Global publication threshold for
alternative-method results

  published_at                        Publication timestamp, nullable

  created_at, updated_at            Audit timestamps
created_by_id                       Administrator reference
Threshold values must be positive integers. A draft period must not
accept public ballots. A closed or archived period must not accept new
ballots.

The two thresholds are independent: - the first-round threshold controls
when the administrator may open the second round; - the alternative
publication threshold controls publication of alternative-method
results.

Reaching the first threshold does not automatically open the second
round.
4.2 candidate
Canonical candidate record, reusable across periods.

  Field                        Purpose
  id                         Primary key
internal_reference         Stable internal identifier
created_at, updated_at   Timestamps

This table is not the historical source of truth for a past election
period. Historical display data must come from the period snapshot
below.
4.3 period_candidate
Immutable candidate snapshot for a specific voting period.

  Field                Purpose
  id                 Primary key
period_id          Foreign key to voting_period
candidate_id       Foreign key to canonical candidate
display_name       Name as displayed in that period
surname_sort_key   Stable alphabetical sorting key
biography          Approved period-specific biography or excerpt
source_url         Candidate source page
image_reference    Optional image reference
status             Active, inactive, withdrawn, pending
display_order      Optional explicit ordering when required
created_at         Timestamp

Constraints: - unique (period_id, candidate_id); - no modification of
a published period's candidate snapshot through ordinary editing; - any
substantive candidate-list change after publication requires a new
period; - minor corrections must be audited and must not silently
rewrite the historical record.
4.4 method_configuration
One configuration per method and period.
  Field                               Purpose
  id                                Primary key

  period_id                         Foreign key

  method_code                       Stable code: plurality,
approval, irv, score,
majority_judgment, two_round

  enabled                           Whether the method is included in
the period

  opens_at, closes_at             Method availability, if applicable

  configuration                     Validated JSONB for method-specific
settings

  algorithm_version                 Version identifier for the counting
implementation
created_at, updated_at          Timestamps
Unique constraint: (period_id, method_code).

JSONB is appropriate for versioned configuration and derived result
structures, but not as an unvalidated container for raw ballots.
Validate configuration against a method-specific schema before it can be
published. Freeze the effective configuration for a published period.

Method configuration includes, as applicable: - score scale minimum and
maximum; - majority-judgment grade order; - tie-handling rules; - method
availability; - algorithm version.
4.5 participant
A pseudonymous participant record scoped to one voting period.

  Field                  Purpose
  id                   Random UUID, primary key
period_id            Foreign key to voting_period
created_at           First participation timestamp
last_activity_at     Last activity timestamp
session_expires_at   Expiration timestamp

The identifier must be generated using a cryptographically secure random
UUID. It must not be derived from an IP address, email address, browser
fingerprint, name or other personal identifier.

No IP address, full user-agent string, name or email field may be stored
in this table.

A participant identifier is used only to associate that participant's
submitted ballots within the same period and to calculate
distinct-participant participation counts. It is not a user account and
does not establish a real-world identity.
4.6 ballot
One immutable record per submitted ballot.
  Field                               Purpose
  id                                Primary key, UUID preferred

  period_id                         Foreign key

  participant_id                    Foreign key to pseudonymous
participant

  method_code                       Method identifier

  stage_code                        single, round_1 or round_2

  is_blank                          Explicit blank outcome

  submitted_at                      Submission timestamp

  validation_version                Ballot validation schema/version
idempotency_key                   Optional request key to prevent
duplicate submission
Constraints: - unique (participant_id, method_code, stage_code); - one
submitted ballot per participant per method and stage; - the two-round
election uses separate round_1 and round_2 ballots; - alternative
methods use single; - submitted ballots are immutable; - duplicate
submissions caused by retries must not create additional ballots.

Do not persist unfinished form state as a submitted ballot. A draft or
incomplete form is not a valid ballot and must not count towards
participation or publication thresholds.
4.7 ballot_entry
Stores candidate-level responses in a structured, validated form.

  Field                   Purpose
  id                    Primary key
ballot_id             Foreign key to ballot
period_candidate_id   Foreign key to period_candidate
selected              Candidate selected in a single-choice ballot
approved              Approval response
rank                  IRV rank, nullable
score                 Score response, nullable
grade_code            Majority-judgment grade, nullable

Constraint: unique (ballot_id, period_candidate_id).

The application must enforce method-specific validity: - plurality and
two-round: exactly one selected candidate; - approval: zero or more
approved candidates; zero approvals submitted as an explicit blank
outcome; - IRV: unique positive ranks, with gaps handled according to
the agreed validation rule; partial rankings allowed; - score: only
values in the configured scale; an unscored candidate is not assigned
zero; - majority judgment: only configured grade codes; an ungraded
candidate is not assigned the lowest grade.

Database check constraints should enforce as much of this as
practicable. The application service must perform complete validation
before insertion.

Do not store raw ballot data as arbitrary JSON. JSON may be used for
diagnostic metadata only when strictly necessary and must not contain
personal data.
4.8 Explicit blank ballots
A blank ballot is a submitted, explicit outcome. It is not a candidate
and must not enter candidate rankings or elimination sets.
- Plurality: a separate explicit blank option.
- Approval: submitting zero approvals is recorded as a blank ballot.
- IRV: explicit blank ballot is recorded separately and excluded from
  active rankings.
- Score and majority judgment: skipped candidates remain
  unscored/ungraded; an entirely blank ballot must be an explicit
  blank submission, not an accidental empty form.
- Condorcet: blank ballots provide no pairwise preference information.
- Two-round election: no blank option, as defined in the functional
  reference.
A partially completed score or grade ballot is not a blank ballot merely
because some candidates were skipped.
4.9 calculation_run
Stores reproducible result snapshots.
  Field                               Purpose
  id                                Primary key

  period_id                         Foreign key

  method_code                       Method being calculated

  algorithm_version                 Exact implementation version

  configuration_hash                Hash of effective method
configuration

  input_hash                        Hash of the exact input dataset or
canonical ballot export

  input_cutoff_at                   Data cutoff timestamp

  result_payload                    Structured JSONB result

  created_at                        Calculation timestamp
created_by_id                     Administrator or system actor
A calculation must be reproducible from the immutable ballots, candidate
snapshot, method configuration and algorithm version.

JSONB is appropriate for the calculated result because its structure
differs by method. It must be schema-validated and versioned.

A correction to an algorithm creates a new calculation run. It must not
silently overwrite the previous run. The public interface must identify
which result is currently published.
4.10 demographic_response
Stores optional demographic answers without a participant or ballot
foreign key.

  Field            Purpose
  id             Primary key
age_group      Optional predefined age range
region_code    Optional French administrative region
gender         woman, man, non_binary, prefer_not_to_say
submitted_at   Timestamp

No participant ID, ballot ID, email address or session key is stored
here. The application must not provide a join path from demographic
responses to ballots.

The gender choices must be presented as: - Femme - Homme - Non binaire -
Je ne souhaite pas répondre

Age group and region are optional. The previously proposed
intention-to-vote question is excluded.
4.11 notification_request
Stores the optional email address for one publication notification. This
table is independent of participants and ballots.
  Field                               Purpose
  id                                Primary key

  period_id                         Foreign key

  email_encrypted                   Email encrypted at application
level or by an equivalent managed
encryption mechanism

  status                            Pending, sending, sent, failed

  attempt_count                     Number of send attempts

  created_at                        Request timestamp

  last_attempt_at                   Last attempt timestamp

  sent_at                           Successful send timestamp, nullable
delete_after                      Deletion deadline
No participant ID or ballot ID is stored. The email is not used to
identify a participant or deduplicate votes.

Requirements: - send one notification after publication; - use
idempotent sending so retries do not cause duplicate messages; - delete
the email and request record after successful sending; - proposed
failure policy: limited retries, then deletion after a documented short
retention period (recommended maximum: seven days after the final failed
attempt); - ensure provider-side delivery logs and retention are
assessed separately; - never use the address for marketing or
newsletters.
4.12 admin_audit_event
Records sensitive administrative operations.

  Field                               Purpose
  id                                Primary key
admin_user_id                     Administrator
action                            Action code
object_type, object_id          Affected record
timestamp                         Event time
before_summary, after_summary   Minimal change summary
request_id                        Correlation identifier, if useful

Do not put passwords, email addresses, ballot contents, session tokens
or other secrets in audit logs. Audit logs must be protected against
ordinary administrator editing.
5. Pseudonymous sessions and IP-address minimisation
5.1 Participant continuity
When a visitor begins participating: 1. Generate a cryptographically
random participant UUID scoped to the current voting period. 2. Store
the participant reference in a secure server-side session. 3. Reuse that
participant reference for the visitor's ballots in that period. 4.
Provide a prominent "Faire participer une autre personne" action. 5.
That action must end the current participant session and create a fresh
participant UUID for the next person.

The application must not use IP addresses, browser fingerprinting or
email addresses to prevent multiple participation.
5.2 Session security and expiry
Use Django's server-side session framework. Configure: - HTTPS-only
session cookies; - HttpOnly; - Secure; - appropriate SameSite
policy; - CSRF protection; - session rotation at appropriate security
boundaries; - inactivity expiry, recommended at 30 days; - explicit
session reset when another person uses the device.

A visitor who loses their session may not be recognisable as the same
participant. This limitation must be documented. Do not attempt to
reconstruct identity using IP addresses or browser fingerprints.
5.3 IP-address handling
The application must not persist IP addresses in its own database,
analytics or application logs.

Deployment requirements: - do not create an IP-address column or
participant fingerprint; - do not log request headers containing client
IPs; - configure reverse-proxy and web-server access logs to omit or
irreversibly truncate client IP addresses where technically possible; -
inspect OVHcloud network, security and infrastructure logging
separately; - document any unavoidable provider-side processing, its
purpose and retention; - do not claim that all IP processing is
eliminated until the hosting configuration and provider terms have been
verified.

Do not retain full user-agent strings or create browser fingerprints.
6. Publication-threshold calculation
The agreed global publication threshold is based on the
least-submitted enabled alternative method, not on the total number
of ballots and not on the number of people who completed every method.

For every alternative method enabled for the period, calculate:

method_participants = COUNT(DISTINCT participant_id) for valid
submitted ballots for that method.

Then:

publication_progress = MIN(method_participants across enabled alternative methods)

The alternative-method results may be published when:

publication_progress >= alternative_publication_threshold

Example:

  Alternative method           Distinct participants with a valid ballot
  Plurality                                                          120
Approval                                                           110
IRV                                                                 95
Score                                                               80
Majority judgment                                                   70
Publication progress                                        70

Important interpretation: - A participant who submits five methods
contributes once to each of those five method counts. - A participant
who submits only one method contributes only to that method's count. -
Participants are not multiplied by the number of ballots they submit. -
The minimum is a conservative coverage indicator. It does not prove
that the same participants completed all methods. - The interface must
show the count for each method as well as the global minimum, so users
can understand where participation is lower. - Disabled methods are
excluded from the minimum. - The set of enabled methods must be frozen
when the period is published. Changing it later requires a documented
administrative action and a recalculation of the publication
condition. - The threshold must be evaluated using valid submitted
ballots only. Drafts, abandoned forms and invalid submissions do not
count.

The administrator controls publication. Reaching the threshold makes
publication possible; it does not silently publish results if the agreed
publication workflow requires an explicit administrative action.

The two-round opening threshold is separate and counts distinct
participants with a valid first-round ballot.
7. Counting-engine requirements
Each method is implemented as a pure function or small group of pure
functions. The function receives canonical validated input and a frozen
configuration, and returns a structured result.

Suggested modules:
counting/
├── common.py
├── plurality.py
├── approval.py
├── irv.py
├── score.py
├── majority_judgment.py
├── condorcet.py
├── two_round.py
└── schemas.py
The counting package must not: - access the database; - make network
requests; - change ballots; - depend on HTML or presentation code; -
infer preferences not explicitly expressed.
Required outputs
  Method                              Minimum result information
  Plurality                           Votes, valid denominator, blank
count, percentages, ranking

  Approval                            Approval totals, valid denominator,
blank count, ranking

  IRV                                 Every round, continuing votes,
exhausted ballots, eliminations,
transfers, winner or terminal tie

  Score                               Sum, number of valid scores,
average, blank ballots

  Majority judgment                   Grade distribution, median grade,
complete tie-break trace, terminal
tie

  Condorcet                           Pairwise matrix,
A-over-B/B-over-A/incomparable
counts, coverage, winner or cycle
Two-round                           First-round totals, qualification,
second-round totals, participation
changes
The exact edge-case rules must be defined before an algorithm is
considered complete. In particular: - IRV simultaneous elimination of
tied last-place candidates and terminal edge cases; - majority-judgment
median convention and full tie-break; - Condorcet treatment of
incomparable preferences and cycles; - ties in first-round qualification
for the two-round election.

If a two-round tie affects which candidates qualify, the system must not
invent a winner. It must block automatic qualification and require a
documented administrative resolution under a published rule.
Testing requirements
Use: - ordinary unit tests; - published reference examples; -
independent implementation comparisons where available; - property-based
tests with Hypothesis; - regression tests for every discovered defect; -
reproducibility tests.

Essential invariants include: - a candidate cannot receive more votes
than the number of eligible ballots; - percentages use the stated
denominator; - blank ballots never enter candidate rankings; - missing
candidate scores are not zero; - exhausted IRV ballots are excluded from
active-vote denominators; - pairwise comparisons never infer an order
from missing information; - identical input, configuration and algorithm
version produce identical output.

The majority-judgment implementation should be checked against a trusted
independent implementation and published examples before production.
8. OVHcloud deployment recommendation
8.1 Provider and location
Preferred provider: OVHcloud.

Use OVHcloud Public Cloud resources in a French region. OVHcloud's
published availability table lists Public Cloud compute and Managed
PostgreSQL in French regions including Paris, Gravelines, Roubaix and
Strasbourg. Product availability and service characteristics must be
reconfirmed when ordering.

Official regional availability:
https://www.ovhcloud.com/fr/public-cloud/regions-availability/

Preferred layout: - Django application on an OVHcloud Public Cloud
compute instance in France; - managed PostgreSQL in a French region,
preferably the same region as the application; - private network
connectivity between application and database where supported; - backups
in a documented French/EU location, with provider terms checked; - DNS
and TLS configuration for the public domain.

Prefer a managed PostgreSQL service over running the database on the
same virtual machine as Django. It reduces operational responsibility
for database maintenance, although backup configuration, restoration
testing, access control and provider terms remain the project's
responsibility.
8.2 Initial sizing
Treat sizing as a starting point to validate, not a capacity guarantee:
  Resource                            Initial target
  Application instance                2--4 vCPU and 4--8 GB RAM

  Managed PostgreSQL                  Small production-capable plan,
initially around 2 vCPU and 4 GB
RAM if available

  Storage                             SSD-backed, sized after estimating
ballots, indexes, backups and
retention

  Network                             Private application-to-database
path where available
Scaling                             Vertical scaling first; add
application instances only if
measured load requires it
Before launch, perform a load test using realistic concurrent voting and
results-page traffic. Confirm database connection limits, storage
headroom and the actual OVHcloud plan limits.

Do not select a plan solely by its advertised price. Verify: - exact
French region; - database version and maintenance policy; - high
availability options; - backup frequency and retention; - restore
procedure and recovery time; - private networking; - data-location
commitments; - subprocessors and contractual data-protection terms; -
support and incident response.
8.3 Production topology
Initial production topology:
Visitors
   |
   | HTTPS
   v
OVHcloud network / reverse proxy
   |
   v
Django application container
   |              |
   |              +--> Transactional email provider
   |
   v
Private network
   |
   v
OVHcloud Managed PostgreSQL
   |
   +--> Managed backups / separately protected backup copy
Do not expose PostgreSQL to the public internet. Restrict database
access to the application network and approved administrative access.
8.4 Containers and deployment
Use Docker for the application. Production should run: - one web
application service; - a one-off migration command during deployment; -
a scheduled task or lightweight worker for notification retries and
maintenance tasks, only when needed.

Do not add Redis or Celery initially. A database-backed notification
queue or scheduled management command is sufficient at this scale,
provided it has safe locking and idempotent retry behaviour.

Use a reverse proxy and Gunicorn. Serve static assets efficiently. Keep
secrets outside the source repository and container image.
8.5 Environments
Maintain three environments: 1. Local development --- developer
machine and disposable local database. 2. Staging ---
production-like environment with synthetic data only. 3. Production
--- real ballots and personal data.

Never copy production ballots or email addresses into staging or local
development. Use synthetic data for tests and demonstrations.
8.6 Backups and recovery
Minimum requirements: - automated database backups; - encrypted backup
storage; - backup retention documented before launch; - a separate
recovery copy where feasible; - regular restoration tests; - documented
recovery procedure; - monitoring of backup failures.

A backup that has never been restored is not a verified recovery plan.
Define recovery-point and recovery-time objectives before production.
9. Security requirements
Administrator access
Use Django's authentication framework, with: - no default administrator
account or weak default password; - Argon2id password hashing; -
mandatory multi-factor authentication for administrator accounts; - rate
limiting and brute-force protection; - secure password reset; -
least-privilege administrator roles; - HTTPS-only access; - audit events
for publication, period changes, candidate changes, threshold changes,
exports and administrative result recalculations.

Do not build custom password storage or authentication.
Application security
- Keep Django security middleware enabled.
- Use CSRF protection on state-changing forms.
- Escape untrusted content and use template auto-escaping.
- Validate all server-side inputs.
- Apply database constraints in addition to form validation.
- Set secure cookie flags.
- Restrict allowed hosts and configure trusted proxy settings
  correctly.
- Use a restrictive Content Security Policy where compatible with the
  frontend.
- Keep dependencies patched and scan them regularly.
- Never expose stack traces, debug pages or secrets in production.
- Protect exports and administrative endpoints.
- Restrict database privileges for the runtime application user.
Abuse prevention
Because the experiment intentionally does not use IP-based voting
restrictions: - use rate limits for expensive endpoints and email
requests; - use CSRF protection and bot mitigation that does not require
persistent tracking; - monitor abnormal submission patterns without
creating unnecessary personal profiles; - provide clear participant
guidance; - do not claim that the system can guarantee one real-world
person equals one participant.
10. Email notification workflow
The optional email address is stored separately from ballots and
participant identifiers.

Workflow: 1. Visitor submits an email address for the publication
notification. 2. Store it separately, encrypted, with the period and
delivery status only. 3. Do not attach participant ID, session ID or
ballot ID. 4. When results are published, enqueue the notification. 5.
Send once, with bounded retries and idempotency. 6. Delete the email
record after successful delivery. 7. If delivery permanently fails,
delete it after the documented failure-retention period (recommended
maximum seven days after the final attempt).

The email provider may retain delivery metadata under its own policy.
This must be reviewed and described accurately in the privacy notice.

No newsletter, advertising or additional messages are permitted.
11. Internationalisation and accessibility
French and English
- French is the default language.
- English is available throughout the public site from launch.
- Use Django's translation framework for interface strings.
- Store candidate names and factual source data separately from
  translated interface strings.
- Keep method rules and ballot values consistent between languages.
- Translate explanatory content with appropriate electoral
  terminology, not literal word substitution.
- Test the full voting journey in both languages, including errors,
  confirmations, results and privacy information.
Accessibility
Target WCAG 2.2 AA: - semantic HTML; - keyboard-operable controls; -
visible focus indicators; - labels and instructions for every form
control; - accessible error messages; - adequate contrast; - no reliance
on colour alone; - charts accompanied by textual or tabular data; -
responsive layout and zoom support.

Reference: https://www.w3.org/TR/WCAG22/
12. Observability, maintenance and operations
Collect operational information needed to maintain the service, but do
not turn it into behavioural tracking.

Requirements: - application error monitoring; - service uptime checks; -
database capacity and connection monitoring; - disk and memory
monitoring; - backup success/failure alerts; - notification delivery
monitoring; - security event logging; - no unnecessary IP addresses,
full user-agent strings, ballot contents or email addresses in
application logs.

Define log retention and access permissions. Separate operational logs
from ballot data.

Maintain: - dependency lock file; - documented upgrade procedure; -
database migration review; - deployment rollback procedure; - incident
response contact and process; - backup restoration runbook; - periodic
security review.
13. Testing and acceptance criteria
The application is not ready for public launch until the following are
satisfied.
Data integrity
- A ballot cannot refer to a candidate outside its period's candidate
  snapshot.
- A participant cannot submit two ballots for the same method and
  stage in the same period.
- A submitted ballot cannot be edited through the public interface.
- A new period cannot alter historical ballots or candidate snapshots.
- Blank, incomplete and missing responses remain distinguishable.
Publication threshold
- Counts distinct participants per enabled alternative method.
- Uses the minimum method count as global progress.
- Excludes invalid, draft and abandoned ballots.
- Does not multiply a participant's contribution because they
  completed several methods.
- Displays per-method participation counts alongside the global
  minimum.
- Recalculates safely if an authorised configuration change affects
  the eligible method set.
Privacy
- No participant-to-demographic or participant-to-email join exists.
- No IP address is stored in application tables.
- Application and proxy logging configuration is inspected and
  documented.
- Email deletion is tested after success and permanent failure.
- "Let another person participate" creates a new participant
  identifier and clears the previous session context.
Counting
- Each algorithm passes reference and edge-case tests.
- Identical input and version produce identical results.
- Result snapshots record algorithm/configuration/input versions.
- Historical calculations can be reproduced.
Security
- Production debug mode is disabled.
- HTTPS and secure cookies are enforced.
- MFA is enabled for administrators.
- Database is not publicly exposed.
- Backups are encrypted and restoration has been tested.
- Administrative actions are audited.
User experience
- Complete voting journey works in French and English.
- Mobile and desktop layouts are usable.
- Keyboard-only operation is tested.
- Results clearly state denominators and method-specific meaning.
- The next-participant action is easy to find immediately after
  demographics.

Phase 4 — Visual and UX specification
Project: Voting systems experiment — French presidential election 2027
Status: Design baseline agreed; to be translated into wireframes and frontend components in Phase 5.
Companion document: phase3_technical_specification.md
1. Purpose and design principles
The website combines an institutional/editorial visual identity with the clarity and analytical quality of data journalism.

The design must support four goals:
1. Neutrality: no candidate, party, voting method or result should receive unjustified visual emphasis.
2. Clarity: visitors should understand what each page asks them to do and how to interpret its information.
3. Low friction: participation should be straightforward, especially on mobile.
4. Appropriate depth: essential information is immediately visible; technical explanations remain available without dominating the experience.
The interface must not imply that the experiment identifies an objectively best candidate or voting system. It demonstrates how different rules and different forms of preference expression can produce different collective outcomes.
1.1 Visual identity
The chosen direction combines:
- Institutional/editorial design: restrained typography, clear hierarchy, whitespace and consistent grids.
- Data-journalism design: carefully labelled charts, rankings, comparison tables and explanatory annotations.
Avoid visual cues that resemble an official government website or suggest political endorsement.
1.2 Colour palette
Name	Hex	Main use
Deep navy	#172B45	Main headings, primary actions
Slate blue	#36566F	Secondary headings, links and chart elements
Teal	#168C83	Progress and completed states
Light grey	#E9EEF1	Borders, separators and muted surfaces
Off-white	#FAFAF7	Main page background


Semantic colours may be used for success, warnings and errors, but must always be accompanied by text or an icon. Colour alone must never communicate meaning.

Candidate colours must be independent of party affiliation, political positioning, polling or perceived likelihood of winning. Use a consistent, accessible palette and retain each candidate's colour throughout a voting period. Do not automatically reassign colours when a later period has a different candidate list.
1.3 Typography
- Headings: Manrope.
- Body text: Inter.
- Numerical data: tabular numerals, especially for scores, percentages and participation counts.
Suggested type scale:
Element	Desktop	Mobile
Page title	36 px	28 px
Section title	24 px	21 px
Card title	18 px	17 px
Body text	16 px	16 px
Supporting text	14 px	14 px
Labels	12–13 px	12–13 px


Use comfortable line lengths and spacing. Do not make explanatory text unnecessarily small to fit more information on screen.
2. Public website structure
The public site uses a consistent header with:
- Project identity/logo.
- Concise navigation.
- French/English language selector.
- Mobile navigation menu.
French is the default language; English must be fully supported. The language switch should preserve the visitor's current page where a translation exists.

Public pages:
1. Homepage.
2. Two-round election.
3. Alternative voting methods.
4. Results and comparison.
5. About.
6. Methodology.
7. Privacy.
The administration area is separate from public navigation and requires authentication.
3. Homepage
3.1 Design objective
The homepage is compact and participation-first. Its main purpose is to explain the experiment quickly and direct visitors to the first voting step.
3.2 Content order
1. Header and language selector.
2. Hero title: « Et si le mode de scrutin changeait le résultat ? »
3. Subtitle: « Une même élection, plusieurs façons de voter, plusieurs résultats possibles. »
4. Brief explanation of the experiment.
5. Primary action: « Participer à l'expérience », leading to the two-round election.
6. Three short participation steps.
7. Brief introduction to alternative voting methods.
8. Participation status/results link.
9. Footer links: About, Methodology and Privacy.
Do not put long methodological explanations, candidate lists or extensive illustrations on the homepage. Link to dedicated pages instead.
3.3 Editorial constraint
Do not claim that the experiment determines which voting system is best. Explain that methods collect different forms of preference information and transform them using different counting rules.
4. Candidate cards and selection states
Candidate presentation must be uniform and politically neutral.
4.1 Candidate card contents
Each candidate card may contain:
- Candidate photograph, when available.
- Candidate name.
- Political affiliation, where supplied by the selected source.
- Short biography reused from ÉlyséeScope.
- Clearly visible source link to the corresponding ÉlyséeScope page.
Candidate display order is alphabetical by surname.
4.2 Consistency requirements
- Same image dimensions and aspect ratio.
- Same typography and information hierarchy.
- Similar visible biography length where practical.
- Same source-link position and styling.
- Neutral placeholder when an image is unavailable.
- Long names and biographies must not distort card dimensions.
- No prominence based on polling, popularity, party or likelihood of winning.
- Do not use party logos or party colours as prominent decorative elements.
4.3 Selection states
Use a restrained but unmistakable selected state, such as a teal border and check icon. Unselected and selected states must remain distinguishable without relying on colour alone.

The same selection treatment should be reused across methods where the interaction is conceptually the same.

No candidate may be preselected. Selecting a candidate must never submit a ballot immediately.
5. Voting interfaces
5.1 Shared page structure
All voting pages should use a common structure:
1. Experiment and method identification.
2. Progress indicator.
3. Short task explanation.
4. Candidate selection area.
5. Method-specific instructions.
6. Validation action.
7. Review/confirmation step.
8. Submission confirmation.
Separate selecting preferences from submitting a ballot. A click on a candidate must not submit the ballot.

Progress should describe actual submitted ballots, not merely visited pages or completed-looking forms. A method is marked Completed only after a valid ballot has been submitted.

Participants may skip methods. The interface must not imply that completing every method is compulsory.
5.2 Method-specific interaction patterns
Plurality
- Single candidate selection.
- Explicit blank-vote option, separate from candidates.
- Exactly one selection or the explicit blank option.
Approval
- Independent checkbox for each candidate.
- Any number of candidates may be selected, including zero.
- Submitting with zero approvals is an explicit blank outcome.
- The interface should not require participants to select at least one candidate.
Instant-runoff voting (IRV)
- Clear ranked list with visible positions.
- Partial rankings allowed.
- Explicit “no further preference” option.
- Drag-and-drop must not be the only ranking mechanism.
- Provide accessible move-up/move-down controls and keyboard operation.
Score voting
- Compact 0–5 scale for each candidate.
- Clearly distinct unscored state.
- Zero is a valid score, not the same as unscored.
Majority Judgment
- Six ordered grades: Excellent, Très bien, Bien, Assez bien, Insuffisant, À rejeter.
- Grade order always visible.
- Clearly distinct ungraded state.
Where practical, display all candidates in a compact, vertically organised interface. Avoid requiring visitors to open each candidate separately just to express a preference.
5.3 Confirmation and state handling
- Provide a review step before final submission.
- Explain clearly whether a submitted ballot can be changed; follow the actual backend rules.
- Preserve already submitted ballots when navigating between methods.
- Preserve unfinished form state where technically appropriate, without confusing a draft with a submitted ballot.
- Display validation errors next to the relevant controls and in an accessible summary.
- Prevent accidental duplicate submission using the backend's idempotency mechanism.
6. Progress and method navigation
Provide a compact participation status component showing the two-round election and alternative methods.

Possible states:
- Not completed.
- In progress (only where a draft genuinely exists).
- Completed.
- Results available.
The component must not imply that every method is required. A completed state means a valid ballot has been submitted.

On desktop, method navigation may use horizontal tabs or a compact side navigation. On mobile, use a compact menu or horizontally scrollable navigation with clear current-page indication.

Navigating between methods must not erase previously submitted ballots.
7. Results page
7.1 Design objective and information hierarchy
The results page is the main analytical interface. It should make the overall findings understandable to general visitors while allowing more interested visitors to inspect detailed results.

The hierarchy is:
1. Overall results and participation.
2. Candidate-centred comparison across methods.
3. Detailed results for each method.
4. Optional methodology, transparency and reproducibility information.
Transparency is important but must not dominate the page. It should be available through discreet links or expandable sections for visitors who want more detail.
7.2 Overall dashboard
At the top, show:
- Experiment and voting-period title.
- Publication status.
- Total distinct participants.
- Valid ballots by method.
- Participation by method.
- Publication coverage indicator.
- Last update/publication timestamp.
Clearly distinguish the number of participants, valid ballots per method and publication coverage.

The agreed alternative-method publication coverage is the minimum of the distinct participant counts for each enabled alternative method. It is a conservative coverage indicator; it does not establish that the same participants completed all methods. Show the per-method counts beside it and explain the indicator briefly, with fuller details available on the Methodology page or in an expandable explanation.
7.3 Candidate-centred comparison
This is a central feature of the results page.

Use one row per candidate and one column per voting method. Show the candidate's rank within each method, not raw measurements from different methods as if they were equivalent.

Requirements:
- Clearly identify the method represented by each column.
- Show ties explicitly, e.g. “2nd equal”.
- Show the number of valid ballots behind each method.
- Explain missing or unavailable rankings.
- Allow visitors to navigate from a method column to its detailed results.
- Keep the two-round election visually separate from alternative methods.
Display a concise note explaining that methods collect different kinds of preference information and that ranks are calculated independently.

Do not calculate a combined ranking by averaging candidate positions across methods. Such an aggregation would introduce another arbitrary rule and could suggest a consensus that the experiment has not measured.
7.4 Detailed results by method
Each method should have its own appropriate visualisation and a consistent structure: result summary, chart/table, relevant denominator, and concise explanation.

Plurality
- Votes and percentages per candidate.
- Blank votes displayed separately.
- Ranking and ties.
- Whether the leading candidate has an absolute majority.
- State clearly which denominator is used for each percentage.
Approval
- Number of approvals per candidate.
- Percentage of valid approval ballots approving each candidate.
- Valid ballot count.
- Explain that percentages need not sum to 100%, because a ballot may approve multiple candidates.
IRV
- Complete round-by-round elimination sequence.
- Candidate totals at each round.
- Eliminated candidate(s).
- Transfers based only on explicit next preferences.
- Exhausted ballots.
- Active-ballot denominator for each round.
- Winning threshold at each round.
- Show both counts and denominators; do not calculate later-round percentages against the original ballot count.
Score voting
- Average score per candidate.
- Number of submitted scores per candidate.
- Scale boundaries.
- Unscored entries must not be treated as zero.
- Make the number of evaluations visible alongside the average.
Majority Judgment
- Full grade distribution per candidate.
- Majority grade/median.
- Successive-median tie-breaking information when relevant.
- Number of valid grades and ungraded entries.
- Do not display or use an arithmetic average as the method's result.
Condorcet
- Pairwise comparison matrix.
- A>B, B>A and incomparable/unknown counts.
- Usable comparison count and coverage for every pair.
- Condorcet winner status.
- Cycles, where present.
- Do not infer missing preferences.
- Do not silently substitute another method's winner when there is no Condorcet winner.
Two-round system
- Separate first-round and second-round results.
- Valid ballot counts and participation for each round.
- Clear distinction between first-round qualification and second-round outcome.
- Where possible, show observable transfers among participants who submitted both ballots.
- Show participation changes without interpreting non-returning participants as politically abstaining.
7.5 Navigation and progressive disclosure
Provide compact navigation to the comparison and method-specific sections. Do not overwhelm visitors with a large filter panel.

Useful optional controls:
- Filter by method.
- Filter by candidate.
- Switch between counts and percentages where meaningful.
- Expand or collapse calculation details.
Keep the default view understandable without requiring visitors to operate filters.
7.6 Downloads
Provide two clear but secondary download actions, near the results title or after the detailed results:
1. Download results — PDF summary containing the overall results, candidate rankings, charts, participation figures and concise explanations.
2. Download methodology — PDF describing the voting rules, counting procedures, configurations, limitations and relevant methodological choices.
Optionally provide aggregated machine-readable data (CSV or JSON) for advanced users. Do not publish individual ballots by default.

Generate downloadable results from the same published calculation data used by the website. Do not maintain a separate manually edited results document, as this risks inconsistencies.
7.7 Transparency and reproducibility
Keep this information available but visually secondary.

An expandable section or discreet link titled “About these results” can explain:
- How votes were counted.
- Which ballots were included.
- Relevant denominators.
- Tie handling.
- Candidate-list version.
- Method configuration and algorithm version.
- Data cutoff and publication timestamps.
The public page should show basic context such as voting period and publication date without turning the results dashboard into a technical audit report.
8. About page
The About page is concise and answers:
- Why was the experiment created?
- Why use the 2027 French presidential election?
- How can visitors participate?
- What can the results show?
- What are the limitations?
Explain that the sample is voluntary and self-selected, not representative of the French population. Results are not a public-opinion poll or an election forecast.

Link to the detailed Methodology page rather than duplicating it.
9. Methodology page
This is the more detailed educational and methodological reference.

Suggested sections:
1. Objectives of the experiment.
2. Recruitment and voluntary participation.
3. Voting procedure and randomised order of alternative methods.
4. Candidate selection and voting-period configuration.
5. How each voting method works and how it is counted.
6. Publication thresholds and participation measures.
7. Statistical and methodological limitations.
8. Data processing and reproducibility.
Explicitly explain that methods do not collect identical information. For example, approval records acceptability, score voting records numerical evaluations, and IRV records ordered preferences. Outcomes therefore reflect both the counting rule and the information participants choose to express.

Explain that randomising the order of alternative methods helps reduce order effects but cannot eliminate every effect of the interface or voting context.
10. Privacy page
The Privacy page is separate from About and Methodology. It should be practical, direct and consistent with the actual technical implementation.

It should explain:
- No participant accounts.
- No name or political affiliation requested.
- No IP-based voting restriction.
- Optional demographic information collected after voting.
- Temporary random participant identifier used to associate ballots within a voting period.
- Pseudonymous nature of the ballot data; do not claim absolute anonymity at database level.
- Optional one-time email notification, stored separately from ballots and participant/session identifiers.
- Email deletion and failed-delivery retention rules.
- Actual data retention periods.
- Data controller, processors and hosting arrangements.
- How to exercise GDPR rights and contact the controller.
Final legal wording must be checked against the real hosting provider, email provider, infrastructure logs, data flows and retention configuration. Do not promise technical guarantees that have not been verified.
11. Administration interface
11.1 Design objective
The administration interface should be as refined and carefully designed as the public website, not treated as an afterthought.

Its visual identity should remain consistent with the project's palette and typography, but its information architecture should be optimised for efficient, safe administrative work.

The intended style is a polished, restrained administrative application:
- Clear and compact navigation.
- Strong information hierarchy.
- Consistent tables and forms.
- Explicit statuses.
- Predictable actions.
- Carefully designed empty, loading, success and error states.
- No unnecessary decoration or dashboard clutter.
It should feel professional and deliberate, not like a generic unstyled backend.
11.2 Layout
Recommended desktop structure:
- Persistent left navigation sidebar.
- Compact top bar with current voting period, administrator identity and session controls.
- Main content area with page title, short context and primary action.
- Breadcrumbs on deeper pages.
- Consistent content width and spacing.
- Tables for structured records; cards only for genuinely useful summaries.
On mobile or narrow screens, the sidebar becomes a compact navigation drawer. Administrative tables must remain usable, with priority columns retained and secondary information available without breaking the layout.
11.3 Administration dashboard
The dashboard should prioritise the current voting period and actions requiring attention.

Suggested content:
- Current period and status.
- Participant and valid-ballot counts.
- Per-method participation.
- First-round and second-round status.
- Alternative-results publication eligibility.
- Recent administrative actions.
- Warnings requiring attention, such as a configuration issue or failed notification.
Avoid excessive charts or vanity metrics. Every dashboard indicator should help the administrator make a decision or identify an issue.
11.4 Navigation
Recommended administration sections:
1. Dashboard.
2. Voting periods.
3. Candidates.
4. Method configuration.
5. Ballots and participation summaries.
6. Calculations and results.
7. Notifications.
8. Audit log.
9. Administration/security settings, where appropriate.
The administration area must remain separate from public navigation.
11.5 Candidate management
Use a searchable, sortable table with:
- Candidate name.
- Current status.
- Source/biography completeness.
- Image availability.
- Last modification.
- Available actions.
Statuses may include active, inactive, withdrawn and pending.

Editing the reusable candidate record must be visually and functionally distinguished from editing a period-specific candidate snapshot. A change to a published period's snapshot must not silently alter historical ballots or published results.

Use a dedicated edit page or structured side panel rather than an overcrowded inline form. Group fields logically: identity, biography/source, image and status.
11.6 Voting-period management
This is one of the most consequential administration workflows and deserves a carefully guided interface.

Provide a list of periods with status labels such as:
- Draft/preparation.
- Published/open.
- Closed.
- Archived.
A dedicated “Create a new voting period” action starts a guided preparation workflow.

The workflow should let the administrator:
1. Set period title, slug and dates.
2. Select and review the candidate list.
3. Create period-specific candidate snapshots.
4. Configure enabled methods and their parameters.
5. Configure first-round and alternative-results publication thresholds.
6. Review a complete configuration summary.
7. Validate the configuration.
8. Explicitly publish the new period.
Draft configuration can be edited before publication. Publishing should be a distinct, confirmed action. Closing or archiving an old period is separate from creating or publishing a new one.

Show clear warnings before actions that affect a published period. Never silently change historical candidate lists, method settings or results.
11.7 Method configuration
Use one consistent configuration form per method, with:
- Enabled/disabled status.
- Method-specific parameters.
- Explanation of the effect of each parameter.
- Validation feedback.
- Configuration version.
- Clear distinction between draft changes and published settings.
Use sensible defaults, but display all important settings explicitly. Avoid exposing raw JSON configuration to ordinary administrators; present validated fields and reserve technical details for an advanced view if needed.

The set of enabled alternative methods is frozen when the period is published, according to the agreed experiment rules. Any authorised exceptional change must be documented and its impact on publication coverage explained.
11.8 Calculation and publication workflow
The interface should distinguish three states:
- Not ready: threshold not reached, configuration invalid or calculations not validated.
- Ready to publish: threshold reached and calculations successfully validated.
- Published: results are available publicly.
Recommended workflow:
1. Run calculations.
2. Display validation status and errors.
3. Show the input/configuration version and calculation timestamp.
4. Allow the administrator to inspect summary results.
5. Show publication eligibility and threshold progress.
6. Require explicit confirmation to publish.
Reaching a threshold makes publication possible; it does not publish automatically.

A recalculation must create a new calculation run and retain the prior run. The interface should make the currently published run clear and preserve an audit trail of publication and replacement actions.
11.9 Notifications
Provide a compact notification management view showing operational status, attempt count and relevant timestamps.

Do not display full email addresses unnecessarily. Do not expose notification records alongside participant or ballot records. The interface must preserve the technical separation between notification data and voting data.
11.10 Audit log
Use a searchable, filterable table of administrative actions:
- Actor.
- Action.
- Object affected.
- Timestamp.
- Outcome.
- Before/after summary where appropriate.
Do not put secrets, full email addresses or ballot contents in the audit log.
11.11 Forms, feedback and destructive actions
Administrative forms should:
- Group related fields.
- Explain non-obvious settings.
- Validate on the server and display actionable errors.
- Preserve entered values when validation fails.
- Clearly distinguish Save draft, Publish, Close and Archive.
- Show success or failure feedback.
- Require explicit confirmation for consequential or destructive actions.
Do not use ambiguous generic buttons such as “OK” for consequential actions. Name the action precisely.
11.12 Security-related UX
Visual design must reinforce, not replace, security controls defined in the technical specification.
- Require authentication and MFA.
- Display session expiry or reauthentication prompts where appropriate.
- Never expose credentials, secrets or sensitive configuration values in the interface.
- Make privileged actions visually and textually explicit.
- Record relevant actions in the audit log.
- Avoid exposing individual ballot data in ordinary administration screens.
- Use role-based permissions if more than one administrator role is introduced.
11.13 Administration quality standard
The administration interface must receive the same design review as the public site. It should be tested for:
- Desktop and mobile usability.
- Keyboard navigation.
- Clear focus and validation states.
- Long tables and large candidate lists.
- Empty and error states.
- Accidental publication prevention.
- Safe handling of unsaved changes.
- Clear distinction between drafts and published configurations.
12. Responsive design
Mobile is a first-class experience, not a compressed desktop layout.
Element	Desktop	Mobile
Candidate cards	2–3 columns	1 column
Method navigation	Horizontal tabs or side navigation	Compact menu/scrollable tabs
IRV ranking	Drag plus keyboard controls	Move-up/down controls
Score scale	Horizontal scale	Responsive horizontal scale
Main voting action	Right aligned or full width	Full width
Progress	Full navigation	Compact status
Results charts	Full chart and table	Responsive chart plus accessible table
Admin navigation	Persistent sidebar	Navigation drawer
Admin tables	Full columns	Priority columns and accessible detail view


Charts must remain readable on narrow screens. Where a chart becomes difficult to interpret, provide an equivalent accessible table rather than forcing the chart into a tiny area.
13. Accessibility and neutrality acceptance criteria
Target WCAG 2.2 AA.
- Sufficient text and interface contrast.
- Keyboard navigation throughout public and administrative workflows.
- Visible focus states.
- Screen-reader labels for candidate choices, ranking positions and chart summaries.
- No meaning conveyed by colour alone.
- No automatic candidate selection.
- No default score or grade.
- Clear distinction between unselected, unscored, ungraded and explicit blank.
- Consistent candidate presentation across methods.
- Accessible alternatives to drag-and-drop.
- Validation errors identified in text and associated with the relevant controls.
- Charts accompanied by labels, values and accessible tabular representations.
- Language changes correctly identify page language for assistive technology.
Reference: WCAG 2.2 — W3C Recommendation.
14. Design-to-implementation principles
The visual layer must not become a second source of counting logic.
- Counting algorithms remain in independent backend modules.
- The results/presentation layer receives validated structured results.
- Charts display supplied results; they do not independently recalculate official results.
- Candidate identity and colour assignments remain stable within a voting period.
- Public results, downloadable PDFs and aggregated exports use the same published calculation data.
- The administration interface operates through validated backend workflows and permissions.
- Draft and published configurations must remain clearly distinct.
The frontend should use reusable components for candidate cards, selection controls, method instructions, progress indicators, result summaries, charts, tables, status labels, forms and confirmation dialogs.

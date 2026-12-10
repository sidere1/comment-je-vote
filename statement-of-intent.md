# Voting Systems Experiment – Project Intention and Principles

**Document:** Project intention note  
**Status:** Initial agreement – December 2026  
**Purpose:** Establish the objectives, principles, methodology and initial functional requirements of the project.

---

# 1. Project objectives

The project aims to create a bilingual educational website demonstrating the influence of electoral systems on election outcomes.

The experiment will use candidates associated with the 2027 French presidential election.

Visitors will be invited to vote using several different electoral systems. Once a sufficient number of valid ballots has been collected, the website will publish the results for each method and allow visitors to compare them.

The project has three complementary objectives:

### 1.1 Educational objective

Explain how different voting systems work, including their counting rules, advantages, limitations and potential consequences.

### 1.2 Experimental objective

Collect actual preferences from participants using different ballot formats and calculate the resulting outcomes.

### 1.3 Comparative objective

Demonstrate how the choice of electoral system can influence:
- The winning candidate.
- The ranking of candidates.
- The expression of voters' preferences.
- The degree of support or opposition expressed towards candidates.

An important principle of the project is that it must not claim to identify the objectively best candidate or the objectively best voting system.

# 2. Fundamental methodological principles

## 2.1 Comparability of results

The different voting methods do not ask exactly the same question.

They collect different types of information:

| Voting method | Information collected |
|---|---|
| Plurality | First choice |
| Approval | Candidates considered acceptable |
| IRV | Ordered preferences |
| Score voting | Numerical evaluation and intensity of support |
| Majority judgment | Qualitative evaluation |
| Condorcet | Pairwise preferences |

Consequently, the results reflect both the counting rules and the information voters choose to express.

The website must explicitly explain this limitation.

A dedicated educational explanation will be provided to visitors:

"The different voting methods do not ask exactly the same question. They provide different ways of expressing preferences. Their results therefore reflect both the counting rules and the information voters choose to express."

The results page will include a comparison of the information collected by each method.

## 2.2 Same participants, all methods

The experiment will follow approach A: participants will be invited to vote using all the available methods.

This allows comparisons using the same participant population.

The following precautions will be implemented:

- The conventional two-round election will always be presented first.
- The order of alternative voting methods will be randomised between participants.
- Completing every voting method will not be mandatory.
- The methods completed by each participant will be recorded.
- Comparisons involving multiple methods will identify the participants who completed the relevant ballots.

The website will acknowledge that ballot order and format can influence expressed preferences. Randomisation can help reduce order effects but cannot eliminate them.

## 2.3 Scientific limitations

The experiment will use voluntary online participation.

The sample will therefore not be representative of the French electorate.

The website must prominently explain that:
- Results are not representative of the French population.
- They do not replace professional opinion polls.
- Participation is voluntary and subject to self-selection bias.
- Results are influenced by recruitment channels, participation levels and timing.
- The experiment is educational and exploratory, not an electoral forecast.

# 3. Candidates and voting periods

## 3.1 Candidate source

The initial candidate list will be based on:

https://www.elyseescope.com/candidats

Candidate biographies will be reused from ÉlyséeScope rather than rewritten.

Each candidate's information will include:
- Name.
- Photograph, where available.
- Biography.
- Political affiliation, where available.
- A link to their corresponding ÉlyséeScope page.

A clearly identifiable "(source)" link will open the relevant ÉlyséeScope page.

Candidate display order will always be alphabetical by surname.

## 3.2 Candidate administration

Administrators will be able to:
- Add candidates.
- Edit candidate information.
- Disable candidates.
- Re-enable previously disabled candidates.
- Configure the active candidate list.

A candidate's withdrawal or removal must not silently alter historical results.

## 3.3 Candidate-list versioning and voting periods

Each voting period will have its own candidate-list version.

This is essential because the results of participants voting with different candidate lists should not automatically be treated as directly comparable.

A voting period will retain:
- Its candidate list and version.
- Its voting methods.
- Its configuration and counting rules.
- Its submitted ballots.
- Its results.
- Its opening and closing dates.

A new voting period should be created when an administrator publishes a substantive change to the candidate list.

Minor administrative corrections, such as correcting a biography or a link, should not necessarily create a new period.

The administrator should be able to prepare changes before publishing a new period.

# 4. Voting methods

The project will initially implement the following methods.

## 4.1 Plurality (first-past-the-post)

**Ballot:** Select exactly one candidate, with an additional explicit blank-vote option.

**Count:** Each ballot gives one vote to the selected candidate. The candidate with the most votes wins.

The explanation will emphasise that the winner does not necessarily have majority support.

## 4.2 Approval voting

**Ballot:** Select any number of candidates.

Selecting zero candidates will be allowed.

**Count:** Each approved candidate receives one point. The candidate with the highest total wins.

The explanation will emphasise that voters express which candidates they consider acceptable rather than selecting only one candidate or ranking everyone.

## 4.3 Instant-runoff voting (IRV / alternative vote)

**Ballot:** Rank candidates in order of preference.

Partial rankings and an explicit "no further preference" option will be allowed.

**Count:**
1. Count each ballot for its highest-ranked continuing candidate.
2. If a candidate obtains more than half of the active votes, that candidate wins.
3. Otherwise, eliminate the candidate or candidates with the fewest votes.
4. Transfer affected ballots to their next-ranked continuing candidate.
5. Repeat until a winner or a terminal condition is reached.

**Rules:**
- Exhausted ballots are excluded from subsequent active-vote totals.
- The majority denominator is the number of active votes in the current round.
- Simultaneous elimination will be used when candidates tie for the fewest votes.
- A single remaining candidate wins, even without an absolute majority of original ballots.

The complete elimination sequence will be displayed on the results page.

The educational explanation will explicitly state that preferences are transferred according to the next preference recorded by the voter, not according to inferred political affinities.

## 4.4 Score voting

**Ballot:** Assign each candidate a score within a configurable range.

The initial scale will be 0–5.

Leaving a candidate unscored will be allowed.

**Count:** Calculate the average score among valid submitted scores for each candidate.

The number of scores received will be displayed alongside the average.

An unscored candidate is not assigned zero.

The educational explanation will emphasise that score voting allows voters to express the intensity of their support or opposition.

## 4.5 Majority judgment

**Ballot:** Assign one grade to each candidate using a named grading scale.

Initial proposed scale:

1. Excellent
2. Very good
3. Good
4. Fair
5. Insufficient
6. Reject

**Count:** Compare candidates using the majority-judgment median and the prescribed successive-median tie-breaking procedure (majority gauge).

The method must not be implemented as a simple average of grades.

The exact algorithm, including even-sized distributions and terminal ties, must be specified and validated before release.

Validation will include comparison against:
- Published reference examples.
- An independent implementation.
- The Majority Judgment Go library, where appropriate.

Reference implementation:

https://github.com/MieuxVoter/majority-judgment-library-go

## 4.6 Condorcet analysis

Condorcet analysis will appear on the results page rather than as an independent ballot.

It will only be calculated when the collected preference data are sufficiently specified.

Pairwise comparisons will use explicit preferences that can be derived from submitted ballots without making assumptions.

For each pair of candidates, the calculation will identify:
- Preferences for A over B.
- Preferences for B over A.
- Ballots that cannot establish a preference between them.

The number of usable comparisons will be displayed.

If a candidate defeats every other candidate head-to-head, that candidate will be identified as the Condorcet winner.

If no Condorcet winner exists, the website will display the majority cycle and explain the Condorcet paradox.

It must never silently substitute the winner of another voting method.

## 4.7 Two-round presidential election

The conventional two-round system will be a separate and distinct part of the experiment.

It will always be presented before the alternative voting methods.

**First round:**
- Participants select one candidate.
- The first-round result is calculated from valid first-round ballots.

**Second round:**
- It will only open when the configured minimum number of valid first-round ballots has been reached.
- The two candidates with the highest first-round results will qualify.
- Participants will be invited to vote again between those two candidates.

The threshold will be configurable in the administration interface and expressed as a number of valid first-round ballots.

Before the threshold is reached, the website will explain that the second round is not yet open.

The results will display:
- First-round results.
- Second-round results.
- Changes in participation.
- Measurable transfers between the two rounds, where the data permit them.

Non-participation in the second round must not automatically be interpreted as a political abstention.

# 5. Blank votes and abstentions

An explicit blank-vote option will be available for voting methods other than the two-round election.

The current intention is that blank votes should be counted and displayed as a separate outcome, rather than being silently discarded.

The distinction between the following must be preserved:
- An explicit blank vote.
- Selecting zero candidates in approval voting.
- Leaving a candidate unscored.
- An incomplete or unsubmitted ballot.
- Not participating in a voting method.

The exact operational meaning of the blank-vote option for each ballot format will be specified before development.

In particular, its interaction with ranking, scoring, majority judgment and Condorcet calculations must be clearly defined.

# 6. Result presentation

The results page will be one of the central features of the website.

It will include:

## 6.1 General statistics

- Total number of participants.
- Number of valid ballots for each method.
- Participation by voting method.
- Incomplete ballots.
- Last update date and time.

## 6.2 Comparison by voting method

A chart will display the results of the different voting systems.

Each method will have its own results and candidate ranking.

The measurements must be appropriate to each method and must not imply that different types of scores are directly interchangeable.

## 6.3 Candidate-centred comparison

A dedicated comparison table will show how each candidate performs under the different voting systems.

It will allow visitors to identify changes in candidate rankings and outcomes.

## 6.4 Detailed results

Depending on the method, visitors will be able to explore:
- Vote totals and percentages.
- Approval totals.
- IRV elimination rounds.
- Average scores and evaluation counts.
- Majority-judgment grade distributions and medians.
- Condorcet pairwise comparison matrices and cycles.
- First-round and second-round results.

## 6.5 Reproducibility

The counting rules and relevant calculation details must be publicly understandable.

Visitors should be able to understand how each result was obtained.

Results must be reproducible from the submitted ballots and the corresponding experiment configuration.

# 7. Additional educational demonstration

A separate interactive demonstration will be developed at a later stage.

It will use a fixed fictional electorate and a predefined set of ballots.

Visitors will be able to observe how different voting systems produce different results when applied to the same underlying preferences.

This feature will be a static, self-contained educational page, developed after the main experiment.

It is not part of the initial implementation.

# 8. Participant information and data collection

The experiment may collect additional optional, anonymous demographic information.

Potential fields include:
- Age group.
- Region.
- Gender, if justified by the research objectives.
- Intention to vote in the 2027 presidential election.

No name, exact address, email address or political affiliation will be requested.

The website must explain:
- Why information is collected.
- Which information is collected.
- How it is used.
- How long it is retained.
- How participants can exercise their applicable data-protection rights.

The sample's limitations must remain clearly visible.

# 9. Shared devices, cookies and participation

Several people may use the same device to participate.

The website must actively encourage this.

There will be no IP-based restriction preventing several people from voting from the same network or device.

After submitting a ballot, a clearly visible action will be provided:

"Let another person participate"

The website will not use advertising or tracking cookies.

The preferred approach is:
- No permanent participant account.
- No advertising or analytics cookies.
- No persistent participant identification.
- Temporary session management where technically necessary.
- Explicit possibility of starting a new participant session.
- Server-side rate limiting.
- Bot mitigation.
- Abuse monitoring.

The system will acknowledge that it cannot reliably distinguish two people using the same device without some form of explicit session separation or identification.

# 10. Administration interface

A private administration interface will be available.

It will provide:

### Candidate management
- Add, edit and disable candidates.
- Manage candidate information and source links.
- Publish candidate-list versions.
- Create and manage voting periods.

### Experiment management
- Enable and disable voting methods.
- Configure voting thresholds.
- Open and close voting phases.
- Configure dates.
- Configure scoring scales.
- View participation statistics.

### Results management
- View detailed results.
- Export ballots and results in CSV and JSON formats.
- Recalculate results.
- Archive experiments.
- Reset an experiment when appropriate.

### Security and monitoring
- Secure administrator authentication.
- Modern password hashing, preferably Argon2id.
- Protection against brute-force attacks and CSRF.
- Administrator action logs.
- Abuse monitoring.
- Database backups.

The initial default credentials admin/toto are abandoned.

The production installation will require secure administrator credentials from the outset.

Changes to candidate lists, voting rules and experiment configuration must be traceable.

# 11. Technical and architectural principles

The application will separate three principal components.

### A. Ballot collection

Responsible for receiving, validating and storing submitted ballots.

### B. Counting engine

Responsible for independently implementing the different electoral methods.

Each counting implementation will have:
- Unit tests.
- Known reference examples.
- Edge-case tests.
- Tie-handling tests.
- Incomplete-ballot tests.
- Reproducibility tests.

### C. Presentation engine

Responsible for displaying:
- Results.
- Rankings.
- Charts.
- Explanations.
- Counting sequences.
- Comparisons.

Original submitted ballots will be preserved in an immutable form, together with the corresponding experiment and candidate-list versions.

The architecture should make it possible to introduce additional voting methods later.

The project should ideally be open source, particularly its counting algorithms and tests.

# 12. Website structure

The proposed website structure is:

1. **Home – Understanding voting systems**
   - Project introduction.
   - Objectives.
   - Methodological limitations.
   - Invitation to participate.

2. **First vote – Two-round election**
   - First round.
   - Second round when activated.

3. **Alternative voting systems**
   - Plurality.
   - Approval.
   - IRV.
   - Score voting.
   - Majority judgment.

4. **Results and comparison**
   - General results.
   - Candidate-centred comparison.
   - Detailed results.
   - Condorcet analysis.

5. **About this experiment**
   - Project rationale.
   - Methodology.
   - Scientific limitations.
   - Privacy.
   - Contact information.

6. **Administration**
   - Private management interface.

Each voting-method page will contain:
- An explanation of the method.
- Its counting rules.
- Advantages and limitations.
- An illustrative example.
- The ballot interface.
- The submitted-vote confirmation.

The interface will include a progress indicator but will not force participants to complete all methods.

# 13. Languages, accessibility and design principles

The website will support:
- French, as the default language.
- English, as a fully supported second language.

All educational content, instructions, validation messages and results explanations must be translated.

The website will be:
- Mobile-first.
- Responsive.
- Accessible by keyboard.
- Compatible with screen readers.
- Designed with sufficient contrast.

Candidate ordering will remain alphabetical in both languages.

# 14. Project development phases

The project will be developed in five distinct phases.

### Phase 1 – Concept and methodology

Clarify the experiment, its rules, methodological limitations and functional requirements.

### Phase 2 – Website structure and content

Define the pages, navigation, educational explanations and all public-facing texts.

### Phase 3 – Technical decisions

Select the programming languages, frameworks, libraries, database and hosting architecture.

### Phase 4 – Visual design

Define the layout, visual identity, colours, typography, components and interactions.

### Phase 5 – Complete developer specification

Produce a comprehensive functional and technical specification, minimising unresolved decisions and implementation ambiguities.

The final document will include the complete requirements, counting rules, database expectations, interfaces, security requirements and test cases.

---

# 15. Guiding principles

The project will follow these principles throughout its development:

1. **Educational transparency:** explain the rules and limitations of every method.
2. **Scientific honesty:** never present a voluntary online sample as representative.
3. **Electoral neutrality:** do not favour candidates or voting systems.
4. **Technical correctness:** validate counting algorithms against reference examples.
5. **Comparability:** make differences between ballot formats explicit.
6. **Data minimisation:** collect only information that serves a defined purpose.
7. **Reproducibility:** make results understandable and independently verifiable.
8. **Accessibility:** make participation possible on different devices and for different users.
9. **Historical integrity:** preserve the candidate lists and rules associated with each voting period.
10. **Extensibility:** design the application so that additional voting methods can be introduced later.

**The ultimate purpose is not to predict the result of the 2027 presidential election. It is to help the public understand how the rules of an election can influence its outcome.**


# Addendum 1 – Additional project decisions

This addendum supplements the initial Project Intention and Principles document.

## 1. Candidate-list and voting-period administration

A new voting period will be created explicitly by an administrator using a dedicated action:

**"Create a new voting period"**

The administrator will be able to prepare candidate-list changes before publishing the new period.

The administration interface will distinguish:
- Editing the unpublished configuration of the current period.
- Creating and publishing a new voting period.
- Closing and archiving an existing period.

A new period will have its own candidate-list version, voting configuration, ballots and results.

## 2. Results publication

Two independent thresholds will be configurable in the administration interface.

### 2.1 Two-round election threshold

Minimum number of valid first-round ballots required to open the second round.

### 2.2 Alternative voting systems results threshold

Minimum number of valid ballots required to publish the alternative voting-system results.

This threshold will be global, not method-specific.

Before the threshold is reached:
- Participation statistics will remain visible.
- The number of ballots received will be displayed.
- Detailed results and winners will remain unpublished.
- Visitors will be informed that the results are pending.

Once the threshold is reached, the results will become publicly available.

## 3. Optional email notification

Visitors may optionally request one email notification when the results become available.

No account creation, marketing, newsletter or other email communication will be implemented.

### Process

1. The visitor enters an email address.
2. The visitor explicitly opts in to receive the notification.
3. No email verification is required.
4. The address is stored separately from voting ballots.
5. When results are published, one notification is sent.
6. The email address and notification record are automatically deleted according to the defined deletion policy.

Limited delivery retries may be implemented.

Email addresses must never be associated with individual voting ballots.

The system will not use these addresses for any other purpose.

### Public-facing explanation

"Your email address will be used exclusively for this notification. It will never be associated with your voting ballots or used for any other purpose. Once the notification has been sent, your email address and notification record will be automatically deleted. No newsletter, no advertising, no further emails."

The privacy notice will explain the actual retention and deletion arrangements, including any necessary treatment of failed deliveries and backups.

## 4. Demographic information

Optional demographic questions will be presented at the end of the participation process, after the voting methods.

Their purpose is to help describe the composition and limitations of the voluntary sample.

They will not be mandatory.

## 5. Administration principles

The administration interface will distinguish between:
- Unpublished configuration changes.
- Published voting periods.
- Archived voting periods.

Changes to published candidate lists or voting rules must not silently modify historical results.

The administrator must explicitly create a new voting period when publishing a substantive candidate-list change.


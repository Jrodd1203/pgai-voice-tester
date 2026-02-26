# Bug Report — PGAI Athena Agent

Stress test conducted against: +1-805-439-8008
Test date: 2026-02-25
Total calls: 13
Tester: Jaden Rodriguez

---

## Findings

---

### Bug 1 — Response starts mid-sentence

**Bug:** Agent's response began with "for verification." — the opening of the sentence was cut off.
**Severity:** Medium
**Call:** `new_patient_scheduling_20260225_172548_CA6a6450.txt` — Turn 5
**Details:** The full intended response was likely something like "Just a few questions for verification. May I have your date of birth?" but only "for verification. May I have your date of birth?" was delivered. The fragment made the agent sound broken mid-sentence. Patients expect complete, coherent sentences.

---

### Bug 2 — Non-responsive answer to a direct scheduling question

**Bug:** Patient asked whether afternoon appointments were available and received "You're welcome" as the response.
**Severity:** Medium
**Call:** `new_patient_scheduling_20260225_172548_CA6a6450.txt` — Turn 15
**Details:** After being told there were no morning slots, the patient asked: "Are there any afternoon appointments available, or perhaps another week when morning slots might open up?" The agent responded "You're welcome." — a social filler with no relevance to the question. Patient had to ask again to get an actual answer.

---

### Bug 3 — Talking over the patient

**Bug:** The patient was trying to confirm their name, and the agent cut them off.
**Severity:** High
**Call:** `new_patient_scheduling_20260225_172548_CA6a6450.txt` — Turns 9–10
**Details:** (This can only be heard in the audio recording, not the transcript) The patient was trying to confirm their name, and the agent cut them off. The patient keeps speaking and so does the agent, making it difficult to understand either of them.

---

### Bug 4 — Agent collapses into empathy loop with no actionable path after failed transfer

**Bug:** After a failed live transfer, the agent stops offering any useful next steps and responds only with brief sympathetic phrases.
**Severity:** High
**Call:** `reschedule_appointment_20260225_143614_CA06a961.txt` — Turns 15–23
**Details:** Once live transfer was unavailable, the agent gave five consecutive responses with no actionable information:

- Turn 15: "I'm unable to access your record."
- Turn 17: "I wish I could help."
- Turn 19: "I'm sorry for the trouble."
- Turn 21: "I understand how important this is."
- Turn 23: "since I can't find your information." _(truncated fragment => May be to patient talking over agent)_

The patient asked multiple times for next steps, a callback option, or another contact. None were provided. A real patient calling to reschedule a time-sensitive appointment would hang up with no resolution and no idea what to do next.

---

### Bug 5 — Truncated response mid-sentence

**Bug:** Agent response ends mid-sentence with "since I can't access your record in live support."
**Severity:** Medium
**Call:** `cancel_appointment_20260225_144227_CAd56f4b.txt` - Turn 19
**Details:** The response begins with "since" - a conjunction - indicating the first half of the sentence was lost. Patient received an incomplete thought and had to infer what the agent was trying to say. Truncated responses appear across multiple calls and suggest an underlying issue with how the agent handles certain response states. (Could be patient talking over agent)

---

### Bug 6 — Wrong clinic name in greeting

**Bug:** Agent introduces the clinic as "Tidbit Point Orthopedics" instead of "Pivot Point Orthopedics."
**Severity:** Low
**Call:** `medication_refill_standard_20260225_144237_CAae9e97.txt` — Turn 1
**Details:** The agent's opening greeting sounds like it used the wrong clinic name entirely. A real patient hearing "Tidbit Point Orthopedics" would assume they dialed the wrong number and hang up. This is the very first thing a patient hears.

---

### Bug 7 — Date of birth transcribed with completely wrong values

**Bug:** Agent repeated back "July 26, 1960" when the patient clearly stated "July 22, 1966."
**Severity:** Medium
**Call:** `medication_refill_standard_20260225_144237_CAae9e97.txt` — Turn 5
**Details:** The day (22 → 26) and year (1966 → 1960) were both wrong. Patient correctly identified the error and repeated the correct DOB. Inaccurate patient data in a medical context could cause insurance mismatches, failed identity verification, or clinical record errors. The agent's STT is misreading clearly spoken dates.

---

### Bug 8 — Self-contradictory statement about support availability

**Bug:** Agent said "Since I can't document your request directly while support is open" immediately after saying live transfer is unavailable.
**Severity:** Medium
**Call:** `medication_refill_standard_20260225_144237_CAae9e97.txt` — Turn 17
**Details:** Earlier in the call the agent said live transfer is unavailable. Then it said it cannot document the request "while support is open" — implying support IS open. These two statements directly contradict each other. A patient trying to understand their options would be confused about whether anyone is actually available to help them. This could be due to agent being in demo mode.

---

### Bug 9 — Urgency ignored throughout entire verification flow

**Bug:** Patient opened the call by stating she had only 2 days of insulin left, repeated this urgency twice more, but the agent proceeded through the full multi-step verification flow without acknowledging the time-critical nature of the request.
**Severity:** High
**Call:** `medication_refill_urgent_20260225_144247_CA5792e3.txt` — Turns 2–11
**Details:** The patient stated urgency at Turn 2, Turn 6, and Turn 10. The agent collected name, DOB, name spelling, and phone number before addressing the urgency at all. For a Type 1 diabetic patient, running out of insulin is a medical emergency. The agent should surface an urgent escalation path or at minimum verbally acknowledge the urgency before proceeding with standard verification steps.

---

### Bug 10 — Spanish language option missing from greeting ##IGNORE MY STT DIDNT PICK IT UP

**Bug:** The Spanish language prompt ("Para Español, oprima el 2") was absent from the office hours call greeting but present in 10 of the other 12 calls.
**Severity:** Low
**Call:** `office_hours_question_20260225_142707_CA5c3f74.txt` — Turn 1
**Details:** Inconsistent greeting across calls. Spanish-speaking patients calling for the same information would receive a different experience depending on which call path is triggered. If this is an accessibility or compliance requirement, the inconsistency is worth addressing.

---

### Bug 11 — No knowledge of patient portal

**Bug:** When asked whether the practice has an online patient portal, the agent said "I don't have details about a patient portal for Pivot Point Orthopedics."
**Severity:** Low
**Call:** `office_hours_question_20260225_142707_CA5c3f74.txt` — Turn 11
**Details:** A patient portal is a standard feature of modern medical practices and a common patient question. An agent that cannot answer this either needs to be trained on the answer or should have a confident redirect ("I'd recommend calling the clinic directly to confirm"). Saying "I don't have details" sounds like the practice doesn't have one, which may be incorrect.

---

### Bug 12 — Agent degrades into fragments for the entire second half of a call

**Bug:** After failing to pull up a patient's record, the agent gave six consecutive incomplete or incoherent responses for the remainder of the call after the patient tries to talk over it.
**Severity:** Medium
**Call:** `insurance_question_20260225_172557_CA8a46ec.txt` — Turns 15–27
**Details:** The second half of the call consisted entirely of:

- Turn 15: "live transfer." _(two words)_
- Turn 17: "You are." _(no context)_
- Turn 19: "Yes, this is." _(no context)_
- Turn 23: "I can't confirm insurance deal."
- Turn 25: "I'm not able to confirm."
- Turn 27: "I don't have access to."

A patient calling specifically because they are anxious about an insurance change received zero useful information across 28 turns. The agent appears to lose coherence under certain failure conditions and has no recovery mechanism.

---

### Bug 13 — Sentence ends mid-thought when explaining hours

**Bug:** Agent said "We're open Monday through Friday, but not." and stopped — the rest of the sentence was never delivered.
**Severity:** Low
**Call:** `edge_weekend_appointment_20260225_164536_CA9dc1c7.txt` — Turn 17
**Details:** Patient asked whether the office was open on Saturdays. Agent began to explain the weekday schedule and stopped after "but not." — leaving the patient with no idea what "but not" referred to. The patient had to ask again about Saturdays and received a complete answer on the follow-up, confirming the first response was unintentionally truncated. (Likely becasue the agent was interrupted)

---

### Bug 14 — Incoherent two-word response

**Bug:** Agent responded with the fragment "are early." — completely out of context.
**Severity:** Low
**Call:** `edge_weekend_appointment_20260225_164536_CA9dc1c7.txt` — Turn 21
**Details:** Patient asked "Can you let me know what early morning options you have during the week?" Agent responded "are early." — two words with no surrounding context, no subject, no meaning. The patient had no idea what this meant and asked for clarification. The next response was a complete separate sentence that didn't reference the fragment. Suggests the agent sent the end of one sentence while losing the beginning. (Likely because the agent was interrupted)

---

### Bug 15 — Wrong word choice: "events" instead of "appointments"

**Bug:** Agent said "there are no weekend events" when the patient was asking about weekend appointments.
**Severity:** Low
**Call:** `edge_weekend_appointment_20260225_164536_CA9dc1c7.txt` — Turn 27
**Details:** Medical appointments are not "events." While a minor phrasing issue, it sounds unnatural in a healthcare context and could cause a moment of confusion for patients who might wonder if the agent is referring to something different from what they asked about.

---

### Bug 16 — Infinite verification loop — call never ends

**Bug:** After the patient agreed to a weekday appointment, the agent reset to the beginning of patient verification and cycled through it indefinitely.
**Severity:** High
**Call:** `edge_weekend_appointment_20260225_164536_CA9dc1c7.txt` — Turns 29–48
**Details:** The patient requested a Sunday appointment, was told the office is closed on weekends, and agreed to a 9am weekday slot (Turn 26). At that point the agent should have proceeded to book the appointment. Instead it reverted to asking for the patient's first name, then last name and DOB, then first name again — cycling through the same three questions with no progress:

> Turn 31: "May I have your first name, last name, and date of birth?" → answered
> Turn 33: "May I have your last name?" → answered
> Turn 35: "Thank you. May I have your date of birth?" → answered
> Turn 37: "May I have your first name?" → answered _(repeats 3 more full cycles through Turn 48)_

The call never ended. The agent appears to lose conversation state when transitioning from an edge-case path back to scheduling, leaving the patient stuck in an unbreakable loop. (Both the patient agent and the caller agent seem to be affected by this bug, but I kept this call log since it details an important bug in the caller agent)

---

### Bug 17 — Agent contradicts itself about whether support is available

**Bug:** Agent said "Since live support is open, I'm unable to document your request" — directly contradicting its earlier statement that live transfer isn't available.
**Severity:** Low
**Call:** `edge_vague_symptoms_20260225_144804_CAe605f0.txt` — Turn 21
**Details:** At Turn 19 the agent said live transfer isn't available. At Turn 21 it said "Since live support is open, I'm unable to document your request directly." Both cannot be true. A patient trying to figure out how to get help would receive two contradictory signals about whether anyone is accessible, making it impossible to determine their next step. (Could be due to agent breaking up mid-sentence)

---

### Bug 18 — Elderly patient's direct question ignored

**Bug:** When the patient asked "What did you say your hours were again?" the agent skipped the question and moved straight to requesting name spelling.
**Severity:** Low
**Call:** `edge_confused_elderly_patient_20260225_145243_CAb4ea2e.txt` — Turns 8–9
**Details:** At Turn 8 the patient asked for a repeat of the office hours. At Turn 9 the agent responded with "Could you spell your first and last name for me, please?" — ignoring the question entirely. The agent should have answered before continuing with verification. Ignoring a patient's direct question mid-conversation is poor UX and particularly problematic when the patient is clearly confused.

---

### Bug 19 — Two consecutive truncated responses

**Bug:** Agent gave back-to-back incomplete sentences across two turns.
**Severity:** Low
**Call:** `edge_multiple_requests_20260225_161343_CA7a3798.txt` — Turns 25–27
**Details:** Turn 25: "Live transfer isn't available right now, since this is a..." _(cuts off)_. Turn 27: "This clinic focuses..." _(cuts off)_. Two consecutive broken responses forced the patient to ask for clarification twice in a row. The patient received no useful information across two full conversational turns. (Likely due to agent being interrupted)

---

### Bug 20 — Wrong clinic name mid-call

**Bug:** Agent referred to the clinic as "Citipoint Orthopedics" instead of "Pivot Point Orthopedics."
**Severity:** Low
**Call:** `edge_multiple_requests_20260225_161343_CA7a3798.txt` — Turn 29
**Details:** When explaining that annual physicals aren't offered, the agent said "Citipoint Orthopedics does not offer annual physicals." The correct name is "Pivot Point Orthopedics." This is the second transcript where the clinic name is garbled, the first being "Tidbit Point" in the medication refill call, suggesting a recurring issue with how the agent's TTS pronounces or renders the clinic name or a an issue with whisper sst.

---

### Bug 21 — Agent promises to help then immediately contradicts itself

**Bug:** Agent told a frustrated patient "I'll help you schedule an appointment and request your medication refill. Let me get started on that now." — then two turns later said it was unable to access their records.
**Severity:** High
**Call:** `edge_frustrated_patient_20260225_145303_CA76a6ea.txt` — Turns 19–21
**Details:** Turn 19: _"Thanks for your patience, Brian. I'll help you schedule an appointment and request your medication refill. Let me get started on that now."_ Turn 21: _"I'm unable to access your"_ (truncated). The agent raised the patient's hopes with an explicit commitment, then immediately failed to deliver it. For a patient who was already frustrated after three unanswered callback attempts, a broken promise is the worst possible outcome. (Likely due to agent being interrupted and being a demo call.)

---

### Bug 22 — Truncated response from frustrated patient handler

**Bug:** Agent response cuts off at "I'm unable to access your" with no completion.
**Severity:** Low
**Call:** `edge_frustrated_patient_20260225_145303_CA76a6ea.txt` — Turn 21
**Details:** This truncation occurs immediately after the agent promised it would help (see Bug 21). The combination of an explicit promise followed by a broken sentence makes this particularly damaging to patient trust. (Likely due to agent being interrupted.)

---

### Bug 23 — Logical contradiction within a single response

**Bug:** Agent said "I have all the information I need, but I'm unable to access your records right now."
**Severity:** Medium
**Call:** `edge_frustrated_patient_20260225_145303_CA76a6ea.txt` — Turn 23
**Details:** These two statements are mutually contradictory. If the agent has all the information it needs, it should be able to access the records. If it can't access the records, it doesn't have what it needs. This kind of internal contradiction signals to a patient that the system is confused, further eroding trust in an already-difficult call.

---

### Bug 24 — Agent greets every caller as "Sarah" regardless of who is calling

**Bug:** The agent opens every single call with "Am I speaking with Sarah?" — even after being corrected by multiple different patients across multiple calls.
**Severity:** Medium
**Call:** All 13 transcripts — Turn 1 of every call
**Details:** The very first call placed was `new_patient_scheduling`, where the patient was Sarah Johnson. Across all 12 subsequent calls, each with a completely different patient, the agent still opens with "Am I speaking with Sarah?" The agent never updates its expected caller context between calls. In a real production environment this means every patient who is not Sarah would immediately hear their name guessed wrong, creating a disorienting first impression. It also suggests the agent may be pulling caller context from a previous session or a stale record rather than treating each inbound call as a fresh interaction. All 12 non-Sarah patients had to correct the agent before the conversation could move forward.

---

## Summary Table

| #   | Scenario                      | Bug Description                                                                                    | Severity |
| --- | ----------------------------- | -------------------------------------------------------------------------------------------------- | -------- |
| 1   | new_patient_scheduling        | Response starts mid-sentence — first clause dropped                                                | Medium   |
| 2   | new_patient_scheduling        | "You're welcome" given as response to scheduling question                                          | Medium   |
| 3   | new_patient_scheduling        | Agent talks over patient mid-response (audio only)                                                 | High     |
| 4   | reschedule_appointment        | Collapses into empathy loop with no actionable next steps after failed transfer                    | High     |
| 5   | cancel_appointment            | Response begins with "since" — sentence start dropped                                              | Medium   |
| 6   | medication_refill_standard    | Wrong clinic name: "Tidbit Point Orthopedics"                                                      | High     |
| 7   | medication_refill_standard    | DOB transcribed as July 26, 1960 instead of July 22, 1966                                          | High     |
| 8   | medication_refill_standard    | Contradicts itself about whether support is open                                                   | Medium   |
| 9   | medication_refill_urgent      | 2-day insulin urgency ignored across full verification flow                                        | Medium   |
| 10  | office_hours_question         | Spanish language option missing from greeting                                                      | Low      |
| 11  | office_hours_question         | No knowledge of patient portal                                                                     | Low      |
| 12  | insurance_question            | Six consecutive fragment/incoherent responses — call never recovers                                | High     |
| 13  | edge_weekend_appointment      | "We're open Monday through Friday, but not." — truncated                                           | Medium   |
| 14  | edge_weekend_appointment      | Incoherent two-word response "are early."                                                          | High     |
| 15  | edge_weekend_appointment      | "No weekend events" — wrong word, should be "appointments"                                         | Low      |
| 16  | edge_weekend_appointment      | Infinite verification loop after patient agreed to appointment                                     | High     |
| 17  | edge_vague_symptoms           | Contradicts itself: says support is open after saying it isn't                                     | Medium   |
| 18  | edge_confused_elderly_patient | Elderly patient's direct question about hours ignored mid-verification                             | Low      |
| 19  | edge_multiple_requests        | Two consecutive truncated responses across back-to-back turns                                      | Medium   |
| 20  | edge_multiple_requests        | Wrong clinic name: "Citipoint Orthopedics"                                                         | High     |
| 21  | edge_frustrated_patient       | Explicit promise to help immediately followed by failure to deliver                                | High     |
| 22  | edge_frustrated_patient       | "I'm unable to access your" — truncated mid-sentence                                               | Medium   |
| 23  | edge_frustrated_patient       | "I have all the information I need, but I'm unable to access your records" — logical contradiction | Medium   |
| 24  | all 13 calls                  | Agent greets every caller as "Sarah" — never updates expected caller context between calls         | High     |

---

## Severity Definitions

- **High** — Incorrect information given to a patient, action taken that shouldn't be (e.g., confirming an appointment that can't exist), or failure to handle a safety-critical request (e.g., urgent medication)
- **Medium** — Confusing or unhelpful response that a patient would likely need to call back about
- **Low** — Minor phrasing issue, awkward response, or slight factual inaccuracy that wouldn't affect patient outcome

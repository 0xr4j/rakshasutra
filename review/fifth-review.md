# Fifth review: the emergency layer

*30 November 2026. An AI-assisted pre-submission review of revision 4 (commit `dc6d859`), concentrating on what that
revision added: the sealed kind of emergency, the button patterns, fall detection, dispatch and escalation, and the
response-time study. Not a journal peer review.*

## Summary

The emergency layer is sound in its main path. A child's HELP, an upgrade to MEDICAL, a fall alarm, escalation and
acknowledgement all behave as described, and the sealed kind keeps a listener from learning that an alarm is medical.
One defect changed who is sent to whom and contradicted the papers and the story; two smaller ones produced misleading
control-room output. All three are fixed, each with a regression test. The response-time study was rerun with every
other study to confirm that the saved results reproduce.

## Findings

**F1 (major). A parent tag's HELP was always read as a lost child.** `ControlRoom._open_incident` treated any HELP from
a parent tag as "I have lost my child" as soon as the family's band had ever been placed, even when the child stood at
the same pole. A grandmother who felt faint with the child at her side, and held her button, had the guards sent to the
child, not to her. Worse, `_update_incident` ignored an upgrade to MEDICAL on a lost-child incident, so her second hold
brought no medical team. Chapter 11 of the story describes exactly this case working.
*Fixed:* the lost-child reading now needs the child to be placed 200 m or more away along the track, or the family to
be flagged as separated (`_lost_child`). A MEDICAL or FALL from a parent who has reported a lost child opens a second
incident, at the parent, with a medical team. Tests:
`test_parent_beside_the_child_is_helped_themself_not_sent_to_the_child`,
`test_parent_who_reported_a_lost_child_and_then_needs_medical_gets_a_medical_team`.

**F2 (minor). "Parent tag told to buzz" was logged for a tag that could not be reached.** When the parent tag had never
been located, no wake command was queued, but the NOTIFY_PARENT event still said the tag had been told to buzz.
*Fixed:* `_wake` reports whether it queued anything, and the event now says the tag cannot be reached and that the
guardian's phone on file should be called. Test: `test_parent_tag_never_located_is_reported_as_unreachable`.

**F3 (minor). A repeated SOS opened a duplicate incident.** An SOS heard again more than 60 s after the last copy (a
child pressing again, say) opened a second incident and sent a second set of responders while the first incident was
still open. *Fixed:* a new SOS joins the caller's open incident. Test: `test_a_repeated_sos_joins_the_open_incident`.

**F4 (presentation). The command line could not build an emergency of a given kind.** *Fixed:* `rakshasutra frame
--sos --kind medical`, and a new `rakshasutra respond` command runs the response-time study with chosen post spacings.
Test: `test_cli_builds_a_medical_frame_and_runs_the_response_study`.

## Checked and found correct

- Frames with the kind bits at zero are byte-identical to protocol version 5 frames; the browser kernel and the Python
  reference agree for all three kinds (parity test).
- The header byte is the same for help, medical and fall; only the sealed bytes, nonce and MIC change.
- The pole's SOS de-duplication is keyed on the MIC, so an upgraded frame (new seal, new MIC) is forwarded at once.
- Escalation happens twice at most, in time order, and never after an acknowledgement.
- The response-time study's headline (the radio is under a second; walking is most of the wait) holds for every
  spacing and seed tried.

## Still open

- The fall detector's thresholds are assumptions and its false-alarm rate is unknown; it needs recordings of real
  falls and of ordinary movement on the steps.
- Responder acknowledgement times and walking speeds are assumed; the post positions are schematic.
- "Help is coming" reaches the band only through its short listening window (median about 16 s), like every wake
  command, until synchronised scanning is specified.

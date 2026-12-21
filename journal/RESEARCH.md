# A pilot and a paper for Rakshasutra

Planning note · 21 December 2026 · No deployment or submission has been made.

## The question worth testing

**How much does waiting for confirmation reduce false separation alerts, and what detection delay does it cost when packets are lost in bursts?**

A possible title is *Detecting Family Separation on Branching Pedestrian Routes under Correlated Packet Loss*. The contribution would be an evaluated trade-off between delay, missed separations, radio airtime and operator workload. Novelty needs a literature review. The existing simulator is a starting point.

## Where to try it

| Setting | First experiment | Main limitation |
|---|---|---|
| Campus with a fork and a covered walkway | Two consenting adults walk together, split, change speed and reunite | Low density and predictable geometry |
| Exhibition or campus festival | Compare operator workload across a quiet period and a queue | Volunteers and event staff must agree to the drill |
| Pilgrimage route | Test an approved short section in parallel with existing staff procedures | Requires local partners, permissions and evidence from earlier trials |
| Museum or zoo | Explore multilingual alerts and guardian handoff using adult role play | Indoor signal reflections and ambiguous floors |
| Industrial training ground | Compare radio delay and time to find a volunteer over different staff routes | Staff privacy and access to the site |

At Vaishno Devi, the Shrine Board already issues RFID access cards during registration. A useful research question is whether an optional family link and an explicit emergency call offer incremental value alongside that process. Verify the existing system with the operator before proposing integration. [Shrine Board registration guidance](https://www.maavaishnodevi.org/blog/yatra-registration)

## A first campus experiment

1. Obtain site permission and appropriate ethics review. Start with adults, synthetic identifiers and no real emergency dispatch. Keep routine safety procedures independent of the experiment.
2. Mount three receivers around a fork. Record receiver clocks, antenna height and a surveyed branch distance. Keep an independent time-stamped ground-truth log of walking together, crossing the separation threshold and reuniting.
3. Include together-only walks, split and reunion, two guardians, brief obstruction, one silent receiver and simulated gateway outages. Use a designated observer to mark each event. Reserve separate sessions for evaluation after calibration.
4. Compare nearest receiver, filtered sightings, and 0/30/60-second confirmation on identical traces. Disable manual SOS for the automatic detection study. Run button-to-server and responder studies separately.
5. Record missing transmissions as well as successes. Fit the distribution of consecutive misses and compare a two-state loss process against independent loss. Measure queue depth, current, device resets and clock drift. Keep timestamps for observation, reception, operator alert, acknowledgement and arrival distinct.
6. Report detected and missed splits, detection by deadline, conditional median and P95, false alerts per family-hour, and uncertainty by walk or session. Include confidence intervals even for zero counts. A pilot estimates variability for later sample sizing.
7. Use journey-specific pseudonyms. Document access, withdrawal and deletion before collection. Publish aggregate results and reproducible synthetic traces only until the risk of identifying a participant from a route has been reviewed.

### What the current experiment establishes

[100 no-SOS walks per setting](../results/separation.csv) use the same trajectories and synthetic losses for all settings. Each had one split. The sample covers approximately 19 family-hours together. At 30 seconds the model recorded zero false alerts. The exact two-sided 95% Poisson interval for the expected count extends to about 3.69, or about 0.19 per family-hour at this exposure. Clustering would require a different uncertainty model. Do not extrapolate a zero rate to a festival.

The [interactive replay](../docs/drill.html) includes a manual SOS and illustrates one trace. The animation and the replay use the same example. Neither represents the statistical experiment. The walk assumes delivery of confirmed traffic unless a configured outage intervenes. The separate SOS study models loss and retries. A simulated server command records intent to notify, without proof that a wearable received it.

## Publication options

Dates checked 21 December 2026. Recheck the official call before choosing a venue. Choose one submission route for a manuscript.

| Venue | Recommended angle and readiness |
|---|---|
| [IEEE Internet of Things Journal special issue](https://ieee-iotj.org/wp-content/uploads/2026/12/Human_Centric_IoT.pdf) | **30 June 2027.** Strongest targeted option if the study connects wearable or fall sensing, edge communication and human response. Quantify interaction across layers and identify the relevant eligibility condition in the cover letter. The current model has no field calibration. |
| [IEEE Internet of Things Journal regular articles](https://ieee-iotj.org/guidelines-for-authors/) | Prefer this if the core contribution stays focused on communications, reliability and edge filtering. |
| [IEEE EIT 2027](https://eit.r4.ieee.org/call-for-papers) | **15 February 2027.** A nearer deadline for a focused sensor-network study. A short experimental result would make the case stronger. |
| [ACM MobiCom 2027](https://www.sigmobile.org/mobicom/2027/) | Ambitious option with a generalizable networking result, strong baselines and a working system. Winter dates were listed as TBD. Watch for demo and student research calls. |
| [ACM/IEEE SenSys](https://sensys.acm.org/) | Longer-term target for real embedded sensing and measured end-to-end behavior. Watch the next open call. |

Before submission, check prior publication, anonymous review, data availability, authorship and AI-use policies. Disclose the public white paper and describe the substantive new work. Keep a record of AI-assisted coding and analysis, verify every reported result, and distinguish author contributions from tool use.

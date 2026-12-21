"""Run every study and save the results. A few minutes on one core; all seeds are fixed.

    python experiments/run_all.py            full run
    python experiments/run_all.py --quick    smaller Monte Carlo sizes, for a smoke test
    python experiments/run_all.py --only-emergency
                                             rerun the family walk, the emergency study and the audit, and keep
                                             every other saved result
"""
import csv
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from rakshasutra import (audit, bloom, capacity, capture, emergency, kinematics, linkbudget, locate,  # noqa: E402
                         lora, power, protocol, resolver, sensitivity, simulate, sync)
from rakshasutra.params import P  # noqa: E402
from rakshasutra.trek import Trek  # noqa: E402

RES = os.path.join(ROOT, "results")
QUICK = "--quick" in sys.argv


def save_csv(name, header, rows):
    with open(os.path.join(RES, name), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def r(x, n=4):
    return round(float(x), n)


def main():
    os.makedirs(RES, exist_ok=True)
    S = {"version": "2026.11", "note": "All values are calculated or simulated. Nothing has been measured."}

    # 1. time on air
    S["airtime_ms"] = {str(b): r(lora.time_on_air(b) * 1000, 2) for b in (7, 8, 15, 16, 64, 200, 222)}
    S["airtime_sos_sf9_ms"] = r(lora.time_on_air(15, sf=9) * 1000, 2)

    # 2. capacity: the recomputed Table IV, a fine curve, and the no-departure variant
    counts = (500, 1000, 2000, 3000)
    rows, S["capacity"] = [], {}
    for arch in list(capacity.ARCHITECTURES) + ["rakshasutra-nodep"]:
        S["capacity"][arch] = []
        for n in counts:
            c = capacity.cell_load("rakshasutra", n, departures=False) if arch.endswith("nodep") \
                else capacity.cell_load(arch, n)
            S["capacity"][arch].append(dict(tags=n, load=r(c.load), loss=r(c.loss), oversize=r(c.oversize_probability),
                                            airtime_s=r(c.airtime_per_s),
                                            streams={s.name: dict(frames_per_s=r(s.frames_per_s), mean_bytes=r(s.mean_bytes, 1),
                                                                  loss=r(c.loss_by_stream[s.name])) for s in c.streams}))
            rows.append([arch, n, r(c.load), r(c.loss), r(c.oversize_probability)])
    save_csv("capacity_table.csv", ["architecture", "tags", "load", "loss", "oversize_probability"], rows)
    curve = []
    for n in range(100, 5001, 100):
        row = [n]
        for arch in ("single", "batch", "rakshasutra"):
            row.append(r(capacity.cell_load(arch, n).loss))
        row.append(r(capacity.cell_load("rakshasutra", n, departures=False).loss))
        curve.append(row)
    save_csv("capacity_curve.csv", ["tags", "single", "batch", "rakshasutra", "rakshasutra_nodep"], curve)
    single, rak = capacity.cell_load("single", 3000), capacity.cell_load("rakshasutra", 3000)
    nodep, batch = capacity.cell_load("rakshasutra", 3000, departures=False), capacity.cell_load("batch", 3000)
    S["airtime_reduction_vs_single"] = r(1 - rak.airtime_per_s / single.airtime_per_s)
    S["airtime_reduction_vs_single_nodep"] = r(1 - nodep.airtime_per_s / single.airtime_per_s)
    S["airtime_change_vs_batch"] = r(rak.airtime_per_s / batch.airtime_per_s - 1)
    S["airtime_change_vs_batch_nodep"] = r(nodep.airtime_per_s / batch.airtime_per_s - 1)
    cross = next(n for n in range(100, 6000, 10)
                 if capacity.cell_load("rakshasutra", n, departures=False).load < capacity.cell_load("batch", n).load)
    S["bloom_pays_from_tags"] = cross
    dep = capacity.deployed_cell()
    dep_nd = capacity.cell_load("rakshasutra", dep.tags, poles=dep.poles, departures=False)
    S["deployed"] = dict(tags=dep.tags, poles=dep.poles, load=r(dep.load), loss=r(dep.loss),
                         load_nodep=r(dep_nd.load), loss_nodep=r(dep_nd.loss))

    # 3. Monte Carlo check of the capacity formula
    secs = 600 if QUICK else 3600
    mc = []
    for arch in ("single", "batch", "rakshasutra"):
        for n in counts:
            sim = simulate.simulate_cell(arch, n, seconds=secs, seed=11)
            model = capacity.cell_load(arch, n)
            mc.append([arch, n, sim["frames"], r(sim["load"]), r(model.load), r(sim["loss"]), r(model.loss)])
    for n in counts:
        sim = simulate.simulate_cell("rakshasutra", n, seconds=secs, seed=11, departures=False)
        model = capacity.cell_load("rakshasutra", n, departures=False)
        mc.append(["rakshasutra-nodep", n, sim["frames"], r(sim["load"]), r(model.load), r(sim["loss"]), r(model.loss)])
    save_csv("montecarlo_cell.csv", ["architecture", "tags", "frames", "load_sim", "load_model", "loss_sim",
                                     "loss_model"], mc)
    # binomial 95% half-width of each simulated loss, treating frames as independent trials (an approximation)
    ci = [1.96 * (m[5] * (1 - m[5]) / max(m[2], 1)) ** 0.5 for m in mc]
    S["montecarlo"] = dict(seconds=secs, frames=sum(m[2] for m in mc),
                           max_ci95=r(max(ci)), min_frames_per_case=min(m[2] for m in mc),
                           max_abs_loss_error=r(max(abs(m[5] - m[6]) for m in mc)),
                           max_abs_load_error=r(max(abs(m[3] - m[4]) for m in mc)))

    # 4. link budget
    lb = linkbudget.table()
    S["link"] = dict(rows=[{k: (r(v, 2) if isinstance(v, float) else v) for k, v in row.items()} for row in lb],
                     margin_50m_db=r(linkbudget.ble_margin_db(50.0), 1), mapl_db=r(linkbudget.lora_mapl_db(), 1),
                     core_zone_gate_m=r(10 ** ((P["ble_tx_dbm"] - P["ble_pl0_db"] - P["ble_body_db"]
                                               - P["rssi_gate_track_dbm"]) / (10 * P["ble_exponent"])), 1),
                     hub_gate_m=r(10 ** ((P["ble_tx_dbm"] - P["ble_pl0_db"] - P["ble_body_db"]
                                         - P["rssi_gate_hub_dbm"]) / (10 * P["ble_exponent"])), 1))
    save_csv("link_curve.csv", ["distance_m", "margin_1m_db", "margin_coded_db", "delivery_1m", "delivery_coded"],
             [[d, r(linkbudget.ble_margin_db(d, P["ble_sens_1m_dbm"]), 2), r(linkbudget.ble_margin_db(d), 2),
               r(linkbudget.delivery_probability(linkbudget.ble_margin_db(d, P["ble_sens_1m_dbm"]))),
               r(linkbudget.delivery_probability(linkbudget.ble_margin_db(d)))] for d in range(1, 301)])

    # 5. power
    coded = power.adv_event_ms("coded")
    S["power"] = dict(
        table=[{k: (r(v) if isinstance(v, float) else v) for k, v in row.items()} for row in power.budget()],
        active_ua=r(power.active_current_ua(), 2), life_warm=r(power.battery_life_months(), 1),
        life_cold=r(power.battery_life_months(cold=True), 1), adv_ms_1m=r(power.adv_event_ms("1m"), 3),
        adv_ms_coded=r(coded, 3), active_ua_coded=r(power.active_current_ua(tx_ms=coded), 1),
        life_warm_coded=r(power.battery_life_months(tx_ms=coded), 1),
        life_cold_coded=r(power.battery_life_months(cold=True, tx_ms=coded), 1),
        droop_unbuffered=r(power.pulse_droop(capacitor_uf=0)["v_min"], 2),
        droop_100uf=r(power.pulse_droop()["v_min"], 2), tau_ms=r(power.pulse_droop()["time_constant_ms"], 1),
        capacitor_needed_uf=r(power.capacitor_needed_uf(), 0), max_pulse_ma=r(power.max_pulse_ma_without_capacitor(), 1))
    save_csv("droop_curve.csv", ["capacitor_uf", "v_min"],
             [[c, r(power.pulse_droop(capacitor_uf=c)["v_min"], 3)] for c in
              (0, 10, 22, 47, 100, 220, 330, 470, 680, 1000, 1500, 2200, 3300, 4700, 10000)])

    # 6. tether
    hours = 14 if QUICK else 140
    tether = []
    for w_ms in (5, 20, 50, 100, 200, 400, 600, 800, 812):
        sim = simulate.simulate_tether(window_s=w_ms / 1000.0, hours=hours, seed=4)
        tether.append([w_ms, r(kinematics.scan_hit_probability(w_ms / 1000.0)), r(sim["hit_rate"]),
                       r(sim["time_in_alarm"]), r(sim["scan_current_ua"], 1)])
    save_csv("tether.csv", ["window_ms", "hit_model", "hit_sim", "time_in_false_alarm", "scan_current_ua"], tether)
    need = kinematics.tether_window_needed_s()
    S["tether"] = dict(hit_5ms=r(kinematics.scan_hit_probability(), 4), miss4_5ms=r(kinematics.tether_false_alarm(), 3),
                       time_in_false_alarm_5ms=tether[0][3], window_needed_ms=r(need * 1000, 0),
                       scan_ua_needed=r(kinematics.parent_tag_scan_ua(need), 0), scan_ua_5ms=r(kinematics.parent_tag_scan_ua(0.005), 1),
                       parent_life_months=r(P["battery_mah"] * 1000 / (P["active_hours"] * (kinematics.parent_tag_scan_ua(need) + power.active_current_ua())
                                                                      + (24 - P["active_hours"]) * P["i_rack_ua"]) / power.DAYS_PER_MONTH, 1),
                       alert_delay_s=kinematics.tether_alert_delay_s(), range_m=r(linkbudget.ble_reliable_range_m(), 0),
                       rssi_gate_30m=r(kinematics.rssi_gate_for_m(30.0), 0))

    # 7. electric vehicles
    passes = 4000 if QUICK else 40000
    ev = []
    for crowd in (0, 50, 100, 150, 200, 300, 400):
        p = kinematics.ble_frame_success(10.0, crowd)
        ev.append([crowd, r(p), r(kinematics.capture_probability(1, frame_success=p)),
                   r(simulate.simulate_ev(1, crowd=crowd, passes=passes, seed=5)["capture"]),
                   r(kinematics.capture_probability(3, frame_success=p))])
    save_csv("ev_capture.csv", ["crowd", "frame_success", "capture_h1_model", "capture_h1_sim", "capture_h3_model"], ev)
    S["ev"] = dict(pass_s=r(kinematics.ev_pass_s(), 2), capture_150=ev[3][2], capture_300=ev[5][2],
                   slow2_h3=r(kinematics.capture_probability(3, adv_interval_s=2.0)),
                   slow5_h3=r(kinematics.capture_probability(3, adv_interval_s=5.0)),
                   slow5_h1=r(kinematics.capture_probability(1, adv_interval_s=5.0)),
                   class_a_s=kinematics.class_a_delay_s(), class_a_walk_m=r(kinematics.walked_m(kinematics.class_a_delay_s()), 0))

    # 8. SOS latency
    trials = 20000 if QUICK else 200000
    S["sos"] = {k: r(v) if isinstance(v, float) else v for k, v in simulate.simulate_sos(trials=trials, seed=6).items()}
    S["sos_500"] = {k: r(v) if isinstance(v, float) else v
                    for k, v in simulate.simulate_sos(tags=500, trials=trials, seed=6).items()}
    S["sos_fiber"] = {k: r(v) if isinstance(v, float) else v
                      for k, v in simulate.simulate_sos(trials=trials, seed=6, fiber=True).items()}

    # 8b. SOS when several poles hear it and forward it (the walk below saw seven)
    S["sos_diversity"] = [{k: r(v) if isinstance(v, float) else v for k, v in
                           simulate.simulate_sos(trials=trials, seed=6, forwarders=k).items()} for k in (1, 2, 3, 7)]
    # the same with no forwarding delay: every copy starts at once, as revision 3 of the pole did
    S["sos_diversity_nojitter"] = [{k2: r(v) if isinstance(v, float) else v for k2, v in
                                    simulate.simulate_sos(trials=trials, seed=6, forwarders=k, jitter_s=0.0).items()}
                                   for k in (3, 7)]

    # 8c. sensitivity to the unmeasured values, and traffic from neighbouring cells
    sens = sensitivity.summary()
    S["sensitivity"] = dict(spacing_m=r(sens["spacing_m"], 1), design_range_m=r(sens["design_range_m"], 1),
                            worst_range_m=r(sens["worst_range_m"], 1),
                            tornado=[{k: (r(v, 2) if isinstance(v, float) else v) for k, v in row.items()}
                                     for row in sens["tornado"]],
                            gates=[{k: (r(v, 1) if isinstance(v, float) else v) for k, v in row.items()}
                                   for row in sens["gates"]],
                            interference=[{k: (r(v) if isinstance(v, float) else v) for k, v in row.items()}
                                          for row in sens["interference"]],
                            coverage=[{k: (r(v, 1) if isinstance(v, float) and k == "range_m" else v)
                                       for k, v in row.items()} for row in sens["coverage"]])
    save_csv("coverage.csv", ["exponent", "phy", "range_m", "reaches_one_pole", "reaches_two_poles"],
             [[x["exponent"], x["phy"], r(x["range_m"], 1), x["one_pole"], x["two_poles"]] for x in sens["coverage"]])
    save_csv("sensitivity_range.csv", ["parameter", "design", "low", "high", "range_low_m", "range_high_m"],
             [[t["parameter"], t["design"], t["low"], t["high"], r(t["range_low_m"], 1), r(t["range_high_m"], 1)]
              for t in sens["tornado"]])
    save_csv("interference.csv", ["cells_sharing_channels", "load", "loss"],
             [[x["cells"], r(x["load"]), r(x["loss"])] for x in sens["interference"]])

    # 8d. capture: the stronger of two colliding frames survives (second review)
    cap_rows = capture.planned_table()
    S["capture"] = dict(rows=[{k: r(v) for k, v in row.items()} for row in cap_rows],
                        surge_nodep=r(capture.loss_with_capture(S["capacity"]["rakshasutra-nodep"][3]["loss"])),
                        check=[dict(load_own=g, load_far=gf,
                                    mc_independent=r(capture.monte_carlo(g, gf, summed=False,
                                                                        seconds=4000 if QUICK else 20000)),
                                    mc_summed=r(capture.monte_carlo(g, gf, summed=True,
                                                                    seconds=4000 if QUICK else 20000)))
                               for g, gf in ((0.038, 0.0), (0.038, 0.19), (0.12, 0.0))])
    for c in S["capture"]["check"]:
        import math as _m
        q_o, q_f = capture.beat_probability(0.0), capture.beat_probability(P["far_cell_offset_db"])
        late = capture.lock_s() / 0.1                    # the Monte Carlo uses 100 ms frames
        q_o, q_f = q_o * (1 + late) / 2, q_f * (1 + late) / 2
        c["closed"] = r(1 - _m.exp(-2 * c["load_own"] * (1 - q_o) - 2 * c["load_far"] * (1 - q_f)))
    S["capture"]["max_abs_error"] = r(max(abs(c["closed"] - c["mc_summed"]) for c in S["capture"]["check"]))
    save_csv("capture.csv", ["cells", "no_capture", "capture_4db", "capture_8db", "capture_12db",
                             "capture_8db_no_timing"],
             [[row["cells"], r(row["no_capture"]), r(row["capture_4db"]), r(row["capture_8db"]), r(row["capture_12db"]),
               r(row["optimistic_8db"])] for row in cap_rows])

    # 8e. what the control room knows about a walking person (second review: an operational metric)
    loc = {}
    for name, sc, cap in (("planned", "planned", False), ("planned_capture", "planned", True),
                          ("surge", "surge", False), ("six_cells", "six-cells", False),
                          ("six_cells_capture", "six-cells", True), ("perfect_radio", None, False)):
        loss = 0.0 if sc is None else locate.chunk_loss(sc, capture=cap)
        w = locate.walks(loss, n_walks=1000 if QUICK else 4000, seed=21)
        loc[name] = {k: (r(v) if isinstance(v, float) else ({str(a): r(b) for a, b in v.items()}
                                                             if isinstance(v, dict) else v)) for k, v in w.items()}
    S["locate"] = loc
    save_csv("locate.csv", ["scenario", "chunk_loss", "err_median_m", "err_p95_m", "age_median_s", "age_p95_s",
                            "unseen_1", "unseen_2", "unseen_3"],
             [[k, v["loss"], v["err_median_m"], v["err_p95_m"], v["age_median_s"], v["age_p95_s"],
               v["unseen_streak"]["1"], v["unseen_streak"]["2"], v["unseen_streak"]["3"]] for k, v in loc.items()])
    traces = {}  # replay identical no-SOS traffic for each confirmation setting
    S["separation"] = [{k: (r(v) if isinstance(v, float) else v)
                        for k, v in locate.separation_delays(n=20 if QUICK else 100, confirm_s=c, traces=traces).items()}
                       for c in (0.0, 30.0, 60.0)]
    save_csv("separation.csv", ["confirm_s", "walks", "flagged", "median_s", "p95_s", "false_alarms",
                                "false_alarms_per_family_hour"],
             [[x["confirm_s"], x["walks"], x["flagged"], x["median_s"], x["p95_s"], x["false_alarms"],
               x["false_alarms_per_family_hour"]] for x in S["separation"]])

    # 8f. the sealing: chance two different status contents in one slot share a nonce
    S["sealing"] = dict(collision_q10=protocol.nonce_collision_bound(10), collision_q3=protocol.nonce_collision_bound(3))

    # 9. Bloom heartbeat and pseudonyms
    save_csv("bloom.csv", ["tags", "false_positive_rate"], [[n, r(bloom.false_positive_rate(n), 5)] for n in range(0, 401, 5)])
    S["bloom"] = dict(fpr_50=r(bloom.false_positive_rate(50)), fpr_100=r(bloom.false_positive_rate(100)),
                      fpr_300=r(bloom.false_positive_rate(300)), cap_1pct=bloom.capacity_for(0.01),
                      cap_5pct=bloom.capacity_for(0.05))
    S["pseudonym_clash_10000"] = r(resolver.collision_probability(10000))

    # 10. the trek
    t = Trek()
    S["trek"] = dict(poles=len(t.poles), zones=[{k: (r(v, 1) if isinstance(v, float) else v) for k, v in z.items()}
                                                for z in t.zone_summary()],
                     end_to_end_km=r(t.distance(1, len(t.poles)) / 1000, 2),
                     branch_example_m=r(t.distance(t.last["himkoti"], t.first["sanjichhat"]), 0))

    walk_and_emergency(S)
    weak_points(S)
    finish(S)


def walk_and_emergency(S):
    t = Trek()
    # 11. the family walk
    w = simulate.family_walk()
    sep = next(e for e in w["room"].events if e.kind == "SEPARATION" and e.time >= w["split_s"])
    sos = next(e for e in w["room"].events if e.kind == "SOS")
    S["walk"] = dict(uplinks=len(w["log"]), split_s=r(w["split_s"], 1), separation_flag_s=r(sep.time, 1),
                     separation_delay_s=r(sep.time - w["split_s"], 1), separation_detail=sep.detail,
                     sos_pressed_s=r(w["sos_s"], 1), sos_alarm_s=r(sos.time, 1), sos_delay_s=r(sos.time - w["sos_s"], 2),
                     sos_pole=sos.pole, events=len(w["room"].events))
    sos_poles = sorted({u["pole"] for u in w["log"] if u["fport"] == 10})
    S["walk"]["sos_poles"] = len(sos_poles)
    S["walk"]["sos_spread_m"] = r(max(t.distance(a, b) for a in sos_poles for b in sos_poles), 0)
    disp = [e for e in w["room"].events if e.kind == "DISPATCH"]
    S["walk"]["dispatch"] = [e.detail for e in disp]
    S["walk"]["notify_parent"] = sum(e.kind == "NOTIFY_PARENT" for e in w["room"].events)

    # 11b. emergencies: from the button (or a fall) to a responder at the caller's side
    trials = 4000 if QUICK else 20000
    base = emergency.simulate_response(trials=trials, seed=11)
    E = dict(radio_median_s=r(base["radio_median_s"], 2), fall_delay_s=r(base["fall_delay_s"], 1),
             fall_median_s=r(base["fall_median_s"], 1), posts=base["posts"], guard_spacing_m=base["guard_spacing_m"],
             escalate_s=P["escalate_s"])
    for kind in ("guard", "medical"):
        E[kind] = {k: r(v) for k, v in base[kind].items()}
    E["guard_sweep"] = [{k: r(v) for k, v in row.items()}
                        for row in emergency.spacing_sweep((500.0, 1000.0, 2000.0), trials=trials, seed=11)]
    E["medical_sweep"] = [{k: r(v) for k, v in row.items()}
                          for row in emergency.spacing_sweep((1000.0, 2000.0), trials=trials, seed=11, kind="medical")]
    S["emergency"] = E
    save_csv("emergency.csv", ["posts_kind", "spacing_m", "posts", "median_s", "p95_s", "within_5min", "within_10min"],
             [["guard"] + [row[k] for k in ("spacing_m", "posts", "median_s", "p95_s", "within_5min", "within_10min")]
              for row in E["guard_sweep"]] +
             [["medical"] + [row[k] for k in ("spacing_m", "posts", "median_s", "p95_s", "within_5min", "within_10min")]
              for row in E["medical_sweep"]] +
             [["medical (six fixed posts)", "", E["posts"]["medical"], E["medical"]["median_s"], E["medical"]["p95_s"],
               E["medical"]["within_5min"], E["medical"]["within_10min"]]])


def weak_points(S):
    """11c. The weak points: listening in step, the SOS channel, signed sightings."""
    trials = 4000 if QUICK else 20000
    mc = sync.simulate_tether_sync(hours=200 if QUICK else 2000, crowd=150, seed=12)
    cmd = sync.simulate_command(trials=trials, seed=12)
    b = sync.band_active_ua()
    S["sync"] = dict(packet_ms=r(sync.sync_packet_ms(), 3), window_ms=r(sync.sync_window_ms(), 3),
                     tag_ua=r(sync.tether_tag_ua(), 2), band_extra_ua=r(sync.tether_band_ua(), 2),
                     packet_success_150=r(sync.sync_packet_success(2.0, 150)),
                     false_alarms_per_hour_150=sync.tether_false_alarm_per_hour(2.0, 150),
                     false_alarms_per_hour_300=sync.tether_false_alarm_per_hour(2.0, 300),
                     mc_alarms=mc["alarms"], mc_hours=mc["hours"], mc_tag_ua=r(mc["tag_ua"], 2),
                     alarm_delay_s=sync.tether_alarm_delay_s(), interval_s=P["sync_interval_s"],
                     command_p_event=r(cmd["p_event"]), command_median_s=r(cmd["median_s"], 2),
                     command_p95_s=r(cmd["p95_s"], 2), command_within_5s=r(cmd["within_5s"]),
                     listen_ua=r(sync.band_listen_ua(), 2), blind_ua=r(sync.blind_scan_ua(), 2),
                     band_before_ua=r(b["before_ua"], 2), band_after_ua=r(b["after_ua"], 2),
                     warm_before=r(b["warm_before"], 2), warm_after=r(b["warm_after"], 2),
                     cold_before=r(b["cold_before"], 2), cold_after=r(b["cold_after"], 2))
    rows = []
    for name, m, wait, rj in (("shared", 0, None, 0.0), ("one reserved", 1, 0.2, 1.0),
                              ("two reserved", 2, 0.5, 1.0), ("three reserved", 3, 0.5, 1.0)):
        row = dict(setup=name, reserved=m, wait_s=wait if wait is not None else P["sos_forward_jitter_s"])
        old = P["sos_reserved_channel"]
        P["sos_reserved_channel"] = max(1, m)
        for k in (1, 3, 7):
            x = simulate.simulate_sos(trials=trials, seed=6, forwarders=k, reserved=m > 0, jitter_s=wait,
                                      retry_jitter_s=rj, samples=True)
            row[f"within_4s_{k}"] = r(float((x["samples"] <= 4.0).sum()) / trials)
        P["sos_reserved_channel"] = old
        row["routine_loss_3000"] = r(capacity.cell_load("rakshasutra", 3000, channels=8 - m, departures=False).loss)
        row["routine_loss_planned"] = r(capacity.cell_load("rakshasutra", S["deployed"]["tags"], poles=S["deployed"]["poles"],
                                                           channels=8 - m, departures=False).loss)
        rows.append(row)
    S["sos_channel"] = rows
    save_csv("sos_channel.csv", list(rows[0]), [list(x.values()) for x in rows])
    S["signed"] = dict(loss_3000=r(capacity.cell_load("rakshasutra-signed", 3000, departures=False).loss),
                       loss_planned=r(capacity.cell_load("rakshasutra-signed", S["deployed"]["tags"], poles=S["deployed"]["poles"],
                                                            departures=False).loss),
                       unsigned_3000=r(capacity.cell_load("rakshasutra", 3000, departures=False).loss),
                       unsigned_planned=r(capacity.cell_load("rakshasutra", S["deployed"]["tags"], poles=S["deployed"]["poles"],
                                                                departures=False).loss),
                       per_chunk=int(P["signed_chunk_tags"]), tuple_bytes=int(P["signed_tuple_bytes"]))


def finish(S):
    # 12. the audit
    items = audit.with_status(audit.entries(S))
    S["audit_summary"] = audit.summary(items)
    S["audit_now"] = audit.summary_now(items)
    with open(os.path.join(RES, "audit.json"), "w") as fh:
        json.dump(items, fh, indent=1)
    with open(os.path.join(RES, "summary.json"), "w") as fh:
        json.dump(S, fh, indent=1)
    print("wrote results/: summary.json, audit.json and", len([f for f in os.listdir(RES) if f.endswith(".csv")]), "CSV files")
    print("audit:", S["audit_summary"])


if __name__ == "__main__":
    if "--only-emergency" in sys.argv:
        with open(os.path.join(RES, "summary.json")) as fh:
            saved = json.load(fh)
        walk_and_emergency(saved)
        weak_points(saved)
        finish(saved)
    else:
        main()

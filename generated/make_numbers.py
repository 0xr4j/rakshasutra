"""Write generated/numbers.tex, generated/tables.tex and AUDIT.md from the saved results.
No number in the book, the white paper, the README or the website is typed by hand."""
import csv
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from rakshasutra.params import P, TABLE  # noqa: E402

with open(os.path.join(ROOT, "results", "summary.json")) as fh:
    S = json.load(fh)
with open(os.path.join(ROOT, "results", "audit.json")) as fh:
    AUDIT = json.load(fh)


def tex(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("<", r"$<$"),
                 (">", r"$>$"), ("|", r"\textbar{}")):
        s = s.replace(a, b)
    return s.replace(" uA", r" \textmu A").replace(" uF", r" \textmu F").replace("-5 C", r"$-5$\,\textdegree C") \
        .replace("25 C", r"25\,\textdegree C").replace(" ohm", r" $\Omega$")


def count_tests():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", os.path.join(ROOT, "tests")],
                         capture_output=True, text=True).stdout
    return int(out.strip().splitlines()[-1].split()[0])


def poisson_ci(k: int, level: float = 0.95) -> tuple[float, float]:
    """Exact (Garwood) interval for a Poisson count k, by bisection on the Poisson CDF."""
    import math as _m

    def cdf(x, lam):
        return sum(_m.exp(-lam) * lam ** i / _m.factorial(i) for i in range(x + 1))

    def solve(f):
        lo, hi = 0.0, 10.0 * (k + 10)
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
        return (lo + hi) / 2
    a = (1 - level) / 2
    low = 0.0 if k == 0 else solve(lambda lam: (1 - cdf(k - 1, lam)) - a < 0 and 1 or -1)
    high = solve(lambda lam: cdf(k, lam) - a > 0 and 1 or -1)
    return low, high


def wake(pole_interval_s: float = 0.020) -> tuple[float, float]:
    """A band's 5 ms scan every 4 s against a token the poles repeat every 20 ms: chance one window catches it, and
    the median wait in seconds (whole windows until the first catch)."""
    import math as _m
    from rakshasutra import kinematics
    p = max(0.0, (P["t_scan_ms"] - kinematics.primary_packet_ms()) / 1000.0 / pole_interval_s)
    windows = _m.ceil(_m.log(0.5) / _m.log(1 - p))
    return p, windows * P["scan_period_ms"] / 1000.0


def numbers():
    cap = {a: {r["tags"]: r for r in rows} for a, rows in S["capacity"].items()}
    L, P_, T, E, O, B, W = S["link"], S["power"], S["tether"], S["ev"], S["sos"], S["bloom"], S["walk"]
    pct = lambda x, n=1: f"{100 * x:.{n}f}"   # noqa: E731
    EM = S["emergency"]
    SY, SC, SG = S["sync"], S["sos_channel"], S["signed"]
    GS = {r["spacing_m"]: r for r in EM["guard_sweep"]}
    MS = {r["spacing_m"]: r for r in EM["medical_sweep"]}
    n = {
        "ToaSos": S["airtime_ms"]["15"], "ToaBloom": f'{S["airtime_ms"]["64"]:.2f}', "ToaChunk": S["airtime_ms"]["200"],
        "ToaSosNine": f'{S["airtime_sos_sf9_ms"]:.1f}',
        "LossSingle": pct(cap["single"][3000]["loss"]), "LossBatch": pct(cap["batch"][3000]["loss"]),
        "LossRak": pct(cap["rakshasutra"][3000]["loss"]), "LossRakNd": pct(cap["rakshasutra-nodep"][3000]["loss"]),
        "LoadSingle": pct(cap["single"][3000]["load"]), "LoadBatch": pct(cap["batch"][3000]["load"]),
        "LoadRak": pct(cap["rakshasutra"][3000]["load"]), "LoadRakNd": pct(cap["rakshasutra-nodep"][3000]["load"]),
        "LossRakLow": pct(cap["rakshasutra"][500]["loss"]), "LossRakNdLow": pct(cap["rakshasutra-nodep"][500]["loss"]),
        "LossBatchLow": pct(cap["batch"][500]["loss"]), "OversizeBatch": pct(cap["batch"][3000]["oversize"], 0),
        "LossChunk": pct(cap["rakshasutra"][3000]["streams"]["arrival chunk"]["loss"], 0),
        "AirRed": pct(S["airtime_reduction_vs_single"]), "AirRedNd": pct(S["airtime_reduction_vs_single_nodep"]),
        "AirVsBatch": pct(S["airtime_change_vs_batch"], 0), "AirVsBatchNd": pct(-S["airtime_change_vs_batch_nodep"], 0),
        "BloomPays": f'{S["bloom_pays_from_tags"]:,}'.replace(",", "{,}"),
        "DepTags": S["deployed"]["tags"], "DepPoles": S["deployed"]["poles"], "DepLoss": pct(S["deployed"]["loss"]),
        "DepLossNd": pct(S["deployed"]["loss_nodep"]),
        "McFrames": f'{S["montecarlo"]["frames"]:,}'.replace(",", "{,}"), "McErr": pct(S["montecarlo"]["max_abs_loss_error"]),
        "RangeAbove": f'{L["rows"][0]["range_m"]:.1f}', "RangeOneM": f'{L["rows"][1]["range_m"]:.0f}',
        "RangeCoded": f'{L["rows"][2]["range_m"]:.0f}', "MarginFifty": L["margin_50m_db"], "Mapl": L["mapl_db"],
        "MaplUnder": L["rows"][3]["mapl_db"], "MarginEightOver": f'{L["rows"][4]["margin_8km_db"]:.1f}',
        "MarginEightUnder": f'{-L["rows"][3]["margin_8km_db"]:.1f}', "MarginFourUnder": f'{L["rows"][3]["margin_4km_db"]:.1f}',
        "MarginFourOver": f'{L["rows"][4]["margin_4km_db"]:.1f}',
        "GateTrackM": f'{L["core_zone_gate_m"]:.0f}', "GateHubM": f'{L["hub_gate_m"]:.1f}',
        "Iactive": P_["active_ua"], "LifeWarm": P_["life_warm"], "LifeCold": P_["life_cold"],
        "AdvCoded": f'{P_["adv_ms_coded"]:.2f}', "AdvOneM": f'{P_["adv_ms_1m"]:.2f}', "IactiveCoded": P_["active_ua_coded"],
        "LifeWarmCoded": P_["life_warm_coded"], "LifeColdCoded": f'{P_["life_cold_coded"]:.1f}',
        "DroopUnbuf": P_["droop_unbuffered"], "DroopCap": P_["droop_100uf"], "CapNeed": f'{P_["capacitor_needed_uf"]:.0f}',
        "PulseMax": P_["max_pulse_ma"], "TauMs": P_["tau_ms"],
        "TetherHit": pct(T["hit_5ms"], 2), "TetherAlarm": pct(T["miss4_5ms"], 0),
        "TetherAlarmSim": pct(T["time_in_false_alarm_5ms"], 0), "TetherWindow": f'{T["window_needed_ms"]:.0f}',
        "TetherUa": f'{T["scan_ua_needed"]:.0f}', "ParentLife": T["parent_life_months"], "TetherRange": f'{T["range_m"]:.0f}',
        "TetherGate": f'{-T["rssi_gate_30m"]:.0f}',
        "EvCap": pct(E["capture_150"]), "EvCapDense": pct(E["capture_300"]), "SlowTwo": pct(E["slow2_h3"], 0),
        "SlowFiveOne": pct(E["slow5_h1"], 0), "ClassAWalk": f'{E["class_a_walk_m"]:.0f}',
        "SosMedian": f'{O["median_s"]:.1f}', "SosFour": pct(O["within_4s"], 0), "SosFirstLoss": pct(O["first_try_loss"], 0),
        "SosPninefive": f'{O["p95_s"]:.1f}', "SosFiberP": f'{S["sos_fiber"]["p95_s"]:.1f}',
        "SosFourLow": pct(S["sos_500"]["within_4s"], 0),
        "BloomFifty": pct(B["fpr_50"]), "BloomHundred": pct(B["fpr_100"]), "BloomThree": pct(B["fpr_300"], 0),
        "BloomCapFive": B["cap_5pct"], "BloomCapOne": B["cap_1pct"], "Clash": pct(S["pseudonym_clash_10000"], 0),
        "WalkSepDelay": f'{W["separation_delay_s"]:.0f}', "WalkSepM": W["separation_detail"].split()[0],
        "WalkSosDelay": f'{W["sos_delay_s"]:.1f}', "WalkUplinks": W["uplinks"],
        "BranchExample": f'{S["trek"]["branch_example_m"] / 1000:.1f}',
        "AuditRep": S["audit_summary"]["reproduced"], "AuditDiff": S["audit_summary"]["differs"],
        "AuditFix": S["audit_summary"]["design fix"], "AuditOpen": S["audit_summary"]["open"], "AuditTotal": len(AUDIT),
        "NowStands": S["audit_now"]["stands"], "NowCorrected": S["audit_now"]["corrected"],
        "NowFixed": S["audit_now"]["fixed"], "NowSpecified": S["audit_now"]["fix specified"],
        "NowOpen": S["audit_now"]["still open"],
        "NowSettled": S["audit_now"]["stands"] + S["audit_now"]["corrected"] + S["audit_now"]["fixed"],
        "NowAddressed": len(AUDIT) - S["audit_now"]["still open"],
        "Ntests": count_tests(), "Nparams": len(TABLE), "Nassumed": sum(1 for t in TABLE if t[3] == "ASSUMED"),
        "Ndefined": sum(1 for t in TABLE if t[3] == "DEFINED"),
        "Npaper": sum(1 for t in TABLE if t[3] == "PAPER"), "Nstandard": sum(1 for t in TABLE if t[3] == "STANDARD"),
        "LossSingleLow": pct(cap["single"][500]["loss"]),
        "LoadRakNdFrac": f'{cap["rakshasutra-nodep"][3000]["load"]:.4f}',
        "LossRakNdFrac": f'{cap["rakshasutra-nodep"][3000]["loss"]:.4f}',
        # added for revision 3: sensitivity, interference, SOS diversity, confidence intervals
        "McCi": pct(S["montecarlo"]["max_ci95"]),
        "SosFourCi": pct(O["within_4s_ci95"], 1),
        "SosFourThree": pct(S["sos_diversity"][2]["within_4s"], 1),
        "SosFourSeven": pct(S["sos_diversity"][3]["within_4s"], 1),
        "SosFirstLossThree": pct(S["sos_diversity"][2]["first_try_loss_all"], 1),
        "RangeWorst": f'{S["sensitivity"]["worst_range_m"]:.0f}',
        "RangeLowN": f'{next(t for t in S["sensitivity"]["tornado"] if t["parameter"] == "ble_exponent")["range_low_m"]:.0f}',
        "RangeHighN": f'{next(t for t in S["sensitivity"]["tornado"] if t["parameter"] == "ble_exponent")["range_high_m"]:.0f}',
        "GateLowBody": f'{S["sensitivity"]["gates"][0]["track_gate_m"]:.0f}',
        "GateHighBody": f'{S["sensitivity"]["gates"][-1]["track_gate_m"]:.0f}',
        "TetherGateLowBody": f'{S["sensitivity"]["gates"][0]["tether_gate_m"]:.0f}',
        "TetherGateHighBody": f'{S["sensitivity"]["gates"][-1]["tether_gate_m"]:.0f}',
        "InterfTwo": pct(S["sensitivity"]["interference"][1]["loss"]),
        "InterfSix": pct(S["sensitivity"]["interference"][-1]["loss"]),
        "InterfOne": pct(S["sensitivity"]["interference"][0]["loss"]),
        "DepSpacing": f'{S["sensitivity"]["spacing_m"]:.0f}',
        # added after the second review: capture, location error, separation delay, sealing bound
        "CapOne": pct(S["capture"]["rows"][0]["capture_8db"]), "CapTwo": pct(S["capture"]["rows"][1]["capture_8db"]),
        "CapSix": pct(S["capture"]["rows"][2]["capture_8db"]),
        "CapSixLow": pct(min(S["capture"]["rows"][2][k] for k in ("capture_4db", "capture_8db", "capture_12db"))),
        "CapSixHigh": pct(max(S["capture"]["rows"][2][k] for k in ("capture_4db", "capture_8db", "capture_12db"))),
        "CapSurge": pct(S["capture"]["surge_nodep"]), "CapMcErr": pct(S["capture"]["max_abs_error"]),
        "LocErrMed": f'{S["locate"]["planned"]["err_median_m"]:.0f}',
        "LocErrPnf": f'{S["locate"]["planned"]["err_p95_m"]:.0f}',
        "LocAgeMed": f'{S["locate"]["planned"]["age_median_s"]:.0f}',
        "LocAgePnf": f'{S["locate"]["planned"]["age_p95_s"]:.0f}',
        "LocErrPerfect": f'{S["locate"]["perfect_radio"]["err_median_m"]:.0f}',
        "LocErrSixPnf": f'{S["locate"]["six_cells"]["err_p95_m"]:.0f}',
        "LocErrSixCapPnf": f'{S["locate"]["six_cells_capture"]["err_p95_m"]:.0f}',
        "LocErrSurgePnf": f'{S["locate"]["surge"]["err_p95_m"]:.0f}',
        "LocUnseenTwo": pct(S["locate"]["planned"]["unseen_streak"]["2"], 2),
        "LocUnseenTwoSurge": pct(S["locate"]["surge"]["unseen_streak"]["2"], 1),
        "LocUnseenThreeSix": pct(S["locate"]["six_cells"]["unseen_streak"]["3"], 1),
        "LocWalks": f'{S["locate"]["planned"]["walks"]:,}'.replace(",", "{,}"),
        "SepWalks": S["separation"][0]["walks"], "SepFlagged": pct(S["separation"][0]["flagged"], 0),
        "SepMedian": f'{S["separation"][0]["median_s"]:.0f}', "SepPnf": f'{S["separation"][0]["p95_s"]:.0f}',
        "SepFalse": S["separation"][0]["false_alarms"],
        "SepFalseRate": f'{S["separation"][0]["false_alarms_per_family_hour"]:.1f}',
        "SepFalseThirty": S["separation"][1]["false_alarms"],
        "SepMedianThirty": f'{S["separation"][1]["median_s"]:.0f}',
        "SepFalseSixty": S["separation"][2]["false_alarms"],
        "SepMedianSixty": f'{S["separation"][2]["median_s"]:.0f}',
        "SepPnfSixty": f'{S["separation"][2]["p95_s"]:.0f}',
        "SealTen": f'{S["sealing"]["collision_q10"]:.1e}'.replace("e-0", "\\times10^{-").rstrip() + "}",
        "SealThree": f'{S["sealing"]["collision_q3"]:.1e}'.replace("e-0", "\\times10^{-").rstrip() + "}",
        "RangeTxLow": f'{next(t for t in S["sensitivity"]["tornado"] if t["parameter"] == "ble_tx_dbm")["range_low_m"]:.0f}',
        # third review
        "CapOneOpt": pct(S["capture"]["rows"][0]["optimistic_8db"]),
        "CapTwoOpt": pct(S["capture"]["rows"][1]["optimistic_8db"]),
        "CapSixOpt": pct(S["capture"]["rows"][2]["optimistic_8db"]),
        "SosFirstLossSeven": pct(S["sos_diversity"][3]["first_try_loss_all"], 1),
        "SosFirstLossThreeNoJit": pct(S["sos_diversity_nojitter"][0]["first_try_loss_all"], 1),
        "SosFourThreeNoJit": pct(S["sos_diversity_nojitter"][0]["within_4s"], 1),
        "SosJitterMs": f'{P["sos_forward_jitter_s"] * 1000:.0f}',
        "RangeOneMHighN": f'{next(c["range_m"] for c in S["sensitivity"]["coverage"] if c["exponent"] == 2.6 and c["phy"] == "1m"):.0f}',
        "HalfSpacing": f'{S["sensitivity"]["spacing_m"] / 2:.0f}',
        "SepFlaggedSixty": pct(S["separation"][2]["flagged"], 0),
        "SepFalseRateThirty": f'{S["separation"][1]["false_alarms_per_family_hour"]:.2f}',
        "SepFalseThirtyLow": f'{poisson_ci(S["separation"][1]["false_alarms"])[0]:.1f}',
        "SepFalseThirtyHigh": f'{poisson_ci(S["separation"][1]["false_alarms"])[1]:.1f}',
        "SepFalseLow": f'{poisson_ci(S["separation"][0]["false_alarms"])[0]:.1f}',
        "SepFalseHigh": f'{poisson_ci(S["separation"][0]["false_alarms"])[1]:.1f}',
        "SepFamilyHours": f'{S["separation"][0]["false_alarms"] / S["separation"][0]["false_alarms_per_family_hour"]:.0f}'
            if S["separation"][0]["false_alarms"] else "0",
        "SepPerHourTwoThousand": f'{2000 * S["separation"][1]["false_alarms_per_family_hour"]:.0f}',
        "WalkSosPoles": S["walk"]["sos_poles"], "WalkSosSpread": f'{S["walk"]["sos_spread_m"]:.0f}',
        "SlotWalkKm": f'{P["slot_seconds"] * P["walk_mps"] / 1000:.1f}',
        "ForgeYears": f'{2 ** 32 / P["sos_per_minute"] / 60 / 24 / 365.25:.0f}',
        "ArrMeanLow": f'{15 * 500 * (1 / P["pass_seconds"] + 1 / P["slot_seconds"]) / P["cell_poles"]:.1f}',
        "ArrMeanHigh": f'{15 * 3000 * (1 / P["pass_seconds"] + 1 / P["slot_seconds"]) / P["cell_poles"]:.1f}',
        "WakeHit": f'{wake()[0] * 100:.0f}', "WakeMedian": f'{wake()[1]:.0f}',
        "TetherTimesBudget": f'{T["scan_ua_needed"] / P_["active_ua_coded"]:.1f}',
        # emergencies (emergency.py; results/emergency.csv)
        "EmRadio": f'{EM["radio_median_s"]:.1f}', "EmWalkShare": f'{EM["guard"]["walk_share"] * 100:.0f}',
        "EmGuardMin": f'{EM["guard"]["median_s"] / 60:.1f}', "EmGuardPnfMin": f'{EM["guard"]["p95_s"] / 60:.0f}',
        "EmGuardFive": f'{EM["guard"]["within_5min"] * 100:.0f}', "EmGuardTen": f'{EM["guard"]["within_10min"] * 100:.0f}',
        "EmGuardPosts": EM["posts"]["guard"], "EmMedPosts": EM["posts"]["medical"],
        "EmGuardHalfMin": f'{GS[500.0]["median_s"] / 60:.1f}', "EmGuardHalfFive": f'{GS[500.0]["within_5min"] * 100:.0f}',
        "EmGuardHalfPosts": f'{GS[500.0]["posts"]:.0f}',
        "EmGuardTwoMin": f'{GS[2000.0]["median_s"] / 60:.1f}', "EmGuardTwoFive": f'{GS[2000.0]["within_5min"] * 100:.0f}',
        "EmMedMin": f'{EM["medical"]["median_s"] / 60:.0f}', "EmMedPnfMin": f'{EM["medical"]["p95_s"] / 60:.0f}',
        "EmMedTen": f'{EM["medical"]["within_10min"] * 100:.0f}', "EmMedWalkM": f'{EM["medical"]["walk_median_m"]:.0f}',
        "EmMedSpacedMin": f'{MS[1000.0]["median_s"] / 60:.1f}', "EmMedSpacedTen": f'{MS[1000.0]["within_10min"] * 100:.0f}',
        "EmFallDelay": f'{EM["fall_delay_s"]:.1f}', "EmFallMin": f'{EM["fall_median_s"] / 60:.0f}',
        "EmEscalate": f'{P["escalate_s"]:.0f}', "EmNoAck": f'{P["responder_no_ack_p"] * 100:.0f}',
        "EmAckMean": f'{P["responder_ack_mean_s"]:.0f}', "EmSpeed": f'{P["responder_speed_mps"]:.1f}',
        "EmHold": f'{P["sos_hold_s"]:.0f}', "EmSecond": f'{P["sos_second_within_s"]:.0f}',
        "EmCancel": f'{P["fall_cancel_s"]:.0f}', "EmStill": f'{P["fall_still_s"]:.0f}',
        # listening in step, the SOS channel, signed sightings (sync.py; results/sos_channel.csv)
        "SyncInterval": f'{SY["interval_s"]:.0f}', "SyncWindow": f'{SY["window_ms"]:.1f}', "SyncTagUa": f'{SY["tag_ua"]:.1f}',
        "SyncBandUa": f'{SY["band_extra_ua"]:.1f}', "SyncFaHour": f'{SY["false_alarms_per_hour_150"]:.3f}',
        "SyncFaHourDense": f'{SY["false_alarms_per_hour_300"]:.2f}', "SyncMcAlarms": SY["mc_alarms"],
        "SyncMcHours": f'{SY["mc_hours"]:,}'.replace(",", "{,}"), "SyncDelay": f'{SY["alarm_delay_s"]:.0f}',
        "SyncSuccess": f'{SY["packet_success_150"] * 100:.1f}',
        "CmdMedian": f'{SY["command_median_s"]:.1f}', "CmdPnf": f'{SY["command_p95_s"]:.1f}',
        "CmdFive": f'{SY["command_within_5s"] * 100:.1f}', "ListenUa": f'{SY["listen_ua"]:.1f}', "BlindUa": f'{SY["blind_ua"]:.1f}',
        "SyncLifeWarm": f'{SY["warm_after"]:.1f}', "SyncLifeCold": f'{SY["cold_after"]:.1f}',
        "ResOneLone": f'{SC[1]["within_4s_1"] * 100:.0f}', "ResOneSeven": f'{SC[1]["within_4s_7"] * 100:.0f}',
        "ResOneThree": f'{SC[1]["within_4s_3"] * 100:.0f}',
        "ResTwoLone": f'{SC[2]["within_4s_1"] * 100:.0f}', "ResTwoThree": f'{SC[2]["within_4s_3"] * 100:.1f}',
        "ResTwoSeven": f'{SC[2]["within_4s_7"] * 100:.1f}', "ResTwoLoss": f'{SC[2]["routine_loss_3000"] * 100:.1f}',
        "ResTwoLossPlanned": f'{SC[2]["routine_loss_planned"] * 100:.1f}',
        "ResThreeLoss": f'{SC[3]["routine_loss_3000"] * 100:.1f}', "ResThreeSeven": f'{SC[3]["within_4s_7"] * 100:.1f}',
        "SignedLoss": f'{SG["loss_3000"] * 100:.1f}', "SignedLossPlanned": f'{SG["loss_planned"] * 100:.1f}',
        "SignedChunk": SG["per_chunk"], "SignedBytes": SG["tuple_bytes"],
        "RetentionH": f'{P["retention_s"] / 3600:.0f}',
        "EmImpact": f'{P["fall_impact_g"]:.1f}', "EmSpacing": f'{P["guard_post_spacing_m"]:,.0f}'.replace(",", "{,}"),
    }
    with open(os.path.join(ROOT, "generated", "numbers.tex"), "w") as fh:
        fh.write("% Written by generated/make_numbers.py from results/summary.json. Do not edit.\n")
        for k, v in n.items():
            fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
    with open(os.path.join(ROOT, "generated", "numbers.json"), "w") as fh:
        json.dump({k: str(v).replace("{,}", ",") for k, v in n.items()}, fh, indent=1)
    return n


def tables():
    out = ["% Written by generated/make_numbers.py. Do not edit."]
    cap = S["capacity"]
    paper = {"raw": "97.7 / 99.9 / 100 / 100", "single": "12.2 / 22.9 / 40.5 / 54.2", "batch": "5.8 / 11.3 / 16.8 / 22.1",
             "rakshasutra": "4.1 / 8.1 / 12.0 / 15.8", "rakshasutra-nodep": "--"}
    names = {"raw": "Raw forwarding (2 s pings)", "single": "Single-event arrivals + raw ID heartbeat",
             "batch": "15 s batching + raw ID heartbeat", "rakshasutra": "Rakshasutra as specified",
             "rakshasutra-nodep": "Rakshasutra without departure lists"}
    body = []
    for a in names:
        cells = " & ".join(f"{100 * r['load']:.1f} / {100 * r['loss']:.1f}" for r in cap[a])
        big = "over 222 B" if cap[a][3]["oversize"] > 0.01 else ("7 B" if a == "raw" else r"$\leq$ 200 B")
        body.append(f"{names[a]} & {cells} & {big} \\\\")
    out.append("\\newcommand{\\TableCapacity}{\\begin{tabular}{@{}p{0.25\\linewidth}rrrrl@{}}\\toprule\n"
               "Forwarding design & 500 & 1,000 & 2,000 & 3,000 & Largest frame\\\\\\midrule\n" + "\n".join(body) +
               "\n\\bottomrule\\end{tabular}}")
    body = [f"{names[a]} & {paper[a]} & " + " / ".join(f"{100 * r['loss']:.1f}" for r in cap[a]) + " \\\\" for a in names]
    out.append("\\newcommand{\\TableCapacityCompare}{\\begin{tabular}{@{}p{0.36\\linewidth}ll@{}}\\toprule\n"
               "Forwarding design & First draft, loss (\\%) & This model, loss (\\%)\\\\\\midrule\n" + "\n".join(body) +
               "\n\\bottomrule\\end{tabular}}")
    rows = S["link"]["rows"]
    body = [f"{tex(r['link'])} & {tex(r['phy'])} & {r['tx_dbm']:+.0f} & {r['roof_db']:.1f} & {r['sens_dbm']:.1f} & "
            + (f"{r['range_m']:.1f} m" if "range_m" in r else f"{r['margin_8km_db']:+.1f} dB") + " \\\\"
            for r in rows]
    out.append("\\newcommand{\\TableLink}{\\begin{tabular}{@{}p{0.30\\linewidth}lrrrl@{}}\\toprule\n"
               "Link & PHY & $P_{tx}$ & Roof & $S_{rx}$ & Range or margin\\\\\\midrule\n"
               + "\n".join(body) + "\n\\bottomrule\\end{tabular}}")
    body = []
    for r in S["power"]["table"]:
        body.append(f"{tex(r['state'])} & " + ("continuous" if r["period_ms"] is None else f"every {r['period_ms'] / 1000:g} s")
                    + f" & {r['peak_ma']:g} & " + ("--" if r["on_ms"] is None else f"{r['on_ms']:g}")
                    + f" & {r['mean_ua']:.2f} \\\\")
    out.append("\\newcommand{\\TablePower}{\\begin{tabular}{@{}p{0.27\\linewidth}lrrr@{}}\\toprule\n"
               "State & Interval & Peak, mA & On, ms & Mean, \\textmu A\\\\\\midrule\n" + "\n".join(body) +
               f"\n\\midrule Total on the trek &&&& {S['power']['active_ua']:.2f} \\\\\n\\bottomrule\\end{{tabular}}}}")
    body = [f"{z['zone']} & {tex(' + '.join(z['segments']))} & {z['km']:.1f} & {z['poles']} & {z['spacing_m']:.0f} & "
            f"{'fibre LAN' if z['fiber'] else 'LoRaWAN'} \\\\" for z in S["trek"]["zones"]]
    out.append("\\newcommand{\\TableZones}{\\begin{tabular}{@{}llrrrl@{}}\\toprule\n"
               "Zone & Segments & km & Poles & Spacing (m) & Backhaul\\\\\\midrule\n" + "\n".join(body) +
               "\n\\midrule & Total & 22.5 & 255 & & \\\\\\bottomrule\\end{tabular}}")
    body = [f"{e['id']} & {tex(e['claim'])} & {tex(e['paper'])} & {tex(e['model'])} {tex(e['unit'])} & {e['verdict']} \\\\"
            for e in AUDIT]
    out.append("\\newcommand{\\TableAudit}{\\begin{longtable}{@{}lp{0.40\\linewidth}p{0.13\\linewidth}p{0.21\\linewidth}l@{}}\\toprule\n"
               "& Claim & First draft & This model & Verdict\\\\\\midrule\\endhead\n" + "\n".join(body) +
               "\n\\bottomrule\\end{longtable}}")
    body = [f"\\texttt{{{tex(k)}}} & \\raggedright {tex(v)} {tex(u)} & {st.lower()} & {tex(src)} \\\\" for k, v, u, st, src in TABLE]
    out.append("\\newcommand{\\TableParams}{\\begin{longtable}{@{}p{0.27\\linewidth}p{0.13\\linewidth}lp{0.30\\linewidth}@{}}\\toprule\n"
               "Parameter & Value & Status & Source or note\\\\\\midrule\\endhead\n" + "\n".join(body) +
               "\n\\bottomrule\\end{longtable}}")
    with open(os.path.join(ROOT, "generated", "tables.tex"), "w") as fh:
        fh.write("\n".join(out) + "\n")


def audit_md(n):
    mark = {"reproduced": "✅ reproduced", "differs": "✏️ differs", "design fix": "🔧 design fix", "open": "❓ open"}
    lines = [
        "# Reproduction audit", "",
        "Every checkable number in the first draft of White Paper WP-01 (October 2026), recomputed by the code in this",
        "repository from the paper's own equations and parameters. The revised paper and the book use the model's",
        "numbers. This file is written by `generated/make_numbers.py` from `results/audit.json`; run",
        "`rakshasutra audit --results results/summary.json` to print it.", "",
        f"**{n['AuditTotal']} claims: {n['AuditRep']} reproduced, {n['AuditDiff']} differ, {n['AuditFix']} need a design "
        f"fix, {n['AuditOpen']} are open.** Nothing here has been measured; every value is calculated or simulated.", "",
        "**The rule for a verdict is fixed in code** (`src/rakshasutra/audit.py`): a number is *reproduced* if the model is",
        "within 1% of the first draft's figure, or within 5% for the three Bluetooth ranges, which the first draft read",
        "off a curve; otherwise it *differs*. The Section column gives the first draft's section numbers, since that is",
        "the document audited; revision 3 of the paper is numbered differently.", "",
        f"**After four review rounds:** {n['NowStands']} stand, {n['NowCorrected']} are corrected in the revised paper, "
        f"{n['NowFixed']} are fixed in the design or the code, {n['NowSpecified']} have a fix specified but not built, and "
        f"{n['NowOpen']} are still open. The last column says which.", "",
        "| | Section | Claim | First draft | This model | Verdict | After four reviews |",
        "|---|---|---|---|---|---|---|"]
    for e in AUDIT:
        lines.append(f"| {e['id']} | {e['section']} | {e['claim']} | {e['paper']} | {e['model']} {e['unit']} | "
                     f"{mark[e['verdict']]} | {e['now']} |")
    lines += ["", "## Notes", ""]
    lines += [f"- **{e['id']}** {e['note']}" for e in AUDIT if e["note"]]
    lines += ["", "## Where each claim stands now", ""]
    lines += [f"- **{e['id']}** {e['now']}: {e['now_note']}" for e in AUDIT
              if e["now"] not in ("stands", "corrected") or e["id"] == "A39"]
    lines += ["", "## What the verdicts mean", "",
              "- **reproduced**: the model gives the first draft's number.",
              "- **differs**: the model gives a different number; the revised paper uses the model's.",
              "- **design fix**: the mechanism does not work as first specified; the note says what does.",
              "- **open**: cannot be settled by calculation; it needs a datasheet check or a measurement.", ""]
    with open(os.path.join(ROOT, "AUDIT.md"), "w") as fh:
        fh.write("\n".join(lines))


def readme(n):
    """README.md from generated/README.tmpl.md: {{Key}} is a number, {{cmd:...}} the output of a command."""
    import re
    import shlex
    with open(os.path.join(ROOT, "generated", "README.tmpl.md"), encoding="utf-8") as fh:
        text = fh.read()

    def run(m):
        args = shlex.split(m.group(1))
        assert args[0] == "rakshasutra"
        out = subprocess.run([sys.executable, "-m", "rakshasutra"] + args[1:], capture_output=True, text=True, cwd=ROOT,
                             env=dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src")))
        return out.stdout.rstrip()
    text = re.sub(r"\{\{cmd:(.+?)\}\}", run, text)
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: str(n[m.group(1)]).replace("{,}", ","), text)
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    n = numbers()
    tables()
    audit_md(n)
    readme(n)
    print(f"wrote generated/numbers.tex ({len(n)} numbers), generated/tables.tex, generated/numbers.json, AUDIT.md")

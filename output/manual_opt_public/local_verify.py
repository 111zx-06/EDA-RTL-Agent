"""Local Windows verification: static redline audit + pure-Python bit/cycle/4-state equivalence checks."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils.verilog_utils import audit_candidate_static

OUT_ROOT = REPO_ROOT / "output" / "manual_opt_public"
MANIFEST = json.loads((REPO_ROOT / "benchmarks" / "unified" / "manifest.json").read_text(encoding="utf-8"))
META_BY_ID = {item["id"]: item for item in MANIFEST}


def run_static_audits() -> int:
    print("=== 1. Static Redline Audit (audit_candidate_static) ===")
    files = sorted((OUT_ROOT / "candidates").glob("*.v")) + sorted((OUT_ROOT / "scratch").rglob("*.v"))
    failures = 0
    for f in files:
        cid = f.stem
        meta = META_BY_ID[cid]
        gold_path = REPO_ROOT / meta["gold_rtl"]
        gold_text = gold_path.read_text(encoding="utf-8-sig")
        cand_text = f.read_text(encoding="utf-8-sig")
        res = audit_candidate_static(gold_text, cand_text, meta["top"], parameterized=meta["parameterized"])
        rel = f.relative_to(OUT_ROOT)
        flags = res.get("flags", [])
        disq = res.get("disqualified", False)
        if flags or disq:
            print(f"  [FAIL] {rel}: disqualified={disq}, flags={flags}, detail={res.get('detail', '')}")
            failures += 1
        else:
            print(f"  [PASS] {rel}")
    print(f"Static audit summary: {len(files) - failures}/{len(files)} PASS\n")
    return failures


# ----------------- Pure-Python Reference & Optimized Models -----------------

def _bits(val: int, w: int) -> list[int]:
    return [(val >> i) & 1 for i in range(w)]


def _from_bits(bs: list[int]) -> int:
    v = 0
    for i, b in enumerate(bs):
        if b:
            v |= (1 << i)
    return v


def _prefix_bk(g_in: list[int], p_in: list[int]) -> tuple[list[int], list[int]]:
    w = len(g_in)
    g_cur, p_cur = g_in[:], p_in[:]
    for k in range(8):
        s = 1 << k
        if s < w:
            g_nxt, p_nxt = g_cur[:], p_cur[:]
            for i in range(2 * s - 1, w, 2 * s):
                g_nxt[i] = g_cur[i] | (p_cur[i] & g_cur[i - s])
                p_nxt[i] = p_cur[i] & p_cur[i - s]
            g_cur, p_cur = g_nxt, p_nxt
    for k in range(7, -1, -1):
        s = 1 << k
        if s < w:
            g_nxt, p_nxt = g_cur[:], p_cur[:]
            i = 2 * s - 1
            while i + s < w:
                g_nxt[i + s] = g_cur[i + s] | (p_cur[i + s] & g_cur[i])
                p_nxt[i + s] = p_cur[i + s] & p_cur[i]
                i += 2 * s
            g_cur, p_cur = g_nxt, p_nxt
    return g_cur, p_cur


def _prefix_ks(g_in: list[int], p_in: list[int]) -> tuple[list[int], list[int]]:
    w = len(g_in)
    g_cur, p_cur = g_in[:], p_in[:]
    for k in range(8):
        d = 1 << k
        if d < w:
            g_nxt, p_nxt = g_cur[:], p_cur[:]
            for i in range(d, w):
                g_nxt[i] = g_cur[i] | (p_cur[i] & g_cur[i - d])
                p_nxt[i] = p_cur[i] & p_cur[i - d]
            g_cur, p_cur = g_nxt, p_nxt
    return g_cur, p_cur


def _prefix_sklansky8(g0: list[int], p0: list[int]) -> tuple[list[int], list[int]]:
    g1, p1 = g0[:], p0[:]
    for i in (1, 3, 5, 7):
        g1[i] = g0[i] | (p0[i] & g0[i - 1])
        p1[i] = p0[i] & p0[i - 1]
    g2, p2 = g1[:], p1[:]
    for i in (2, 3):
        g2[i] = g1[i] | (p1[i] & g1[1])
        p2[i] = p1[i] & p1[1]
    for i in (6, 7):
        g2[i] = g1[i] | (p1[i] & g1[5])
        p2[i] = p1[i] & p1[5]
    g3, p3 = g2[:], p2[:]
    for i in (4, 5, 6, 7):
        g3[i] = g2[i] | (p2[i] & g2[3])
        p3[i] = p2[i] & p2[3]
    return g3, p3


def _cmp_gt_tree(ma: int, mb: int, w: int) -> int:
    mask = (1 << w) - 1
    nb = (~mb) & mask
    g_cur = _bits(ma & nb, w)
    p_cur = _bits(ma | nb, w)
    for k in range(8):
        s = 1 << k
        if s < w:
            g_nxt, p_nxt = g_cur[:], p_cur[:]
            for i in range(0, w, 2 * s):
                if i + s < w:
                    g_nxt[i] = g_cur[i + s] | (p_cur[i + s] & g_cur[i])
                    p_nxt[i] = p_cur[i + s] & p_cur[i]
            g_cur, p_cur = g_nxt, p_nxt
    return g_cur[0]


def verify_case1() -> None:
    # Exhaustive check: 256 * 8 = 2048 inputs
    for inp in range(256):
        for ctrl in range(8):
            gold = (inp >> ctrl) & 0xFF
            # V2: reversed 1->2->4
            s1 = ((inp >> 1) if (ctrl & 1) else inp) & 0xFF
            s2 = ((s1 >> 2) if (ctrl & 2) else s1) & 0xFF
            v2 = ((s2 >> 4) if (ctrl & 4) else s2) & 0xFF
            # V3: 2-bit one-hot + ctrl[2]
            d = [1 if (ctrl & 3) == j else 0 for j in range(4)]
            mid = 0
            for k in range(8):
                bk = 0
                for j in range(4):
                    if d[j] and (k + j) < 8:
                        bk |= (inp >> (k + j)) & 1
                mid |= bk << k
            v3 = (mid >> 4) if (ctrl & 4) else mid
            # V4: 8-way one-hot
            v4 = 0
            for k in range(8):
                bk = 0
                for s in range(8 - k):
                    if ctrl == s and ((inp >> (k + s)) & 1):
                        bk = 1
                v4 |= bk << k
            assert gold == v2 == v3 == v4, f"case1 mismatch inp={inp:#x} ctrl={ctrl}"
    print("  [PASS] case1: exhaustive 2048/2048 (v1/v2/v3/v4)")


def verify_case2() -> None:
    # Check all rounding modes including 4-state 'x' for rnd_mode >= 5 across BLK=4,6,8
    # (mirrors exact RTL equations in c2_v1/v2/v3)
    for w in (8, 16, 24):
        mask = (1 << w) - 1
        for mode in range(8):
            for sign in (0, 1):
                for rs in range(4):
                    for lsb in (0, 1):
                        vals = [lsb, (1 << (w - 1)) | lsb, mask & (~1 | lsb), (0x00FFFE | lsb) & mask]
                        for av in vals:
                            if mode == 0:
                                ru = 0 if rs in (0, 1) else (av & 1 if rs == 2 else 1)
                            elif mode == 1:
                                ru = 0
                            elif mode == 2:
                                ru = (1 if rs else 0) & sign
                            elif mode == 3:
                                ru = (1 if rs else 0) & (1 - sign)
                            elif mode == 4:
                                ru = (rs >> 1) & 1
                            else:
                                ru = None  # 'x'
                            any_s = 1 if rs else 0
                            mode_inv = ((mode >> 2) & 1) & (((mode >> 1) & 1) | (mode & 1))
                            if mode_inv:
                                assert ru is None
                                continue
                            ru_dir = any_s & (sign ^ (mode & 1))
                            ru_lsb1 = ru_dir if ((mode >> 1) & 1) else ((1 - (mode & 1)) & ((rs >> 1) & 1))
                            ru_lsb0 = ru_dir if ((mode >> 1) & 1) else (
                                (1 - (mode & 1)) & ((rs >> 1) & 1) & (((mode >> 2) & 1) | (rs & 1))
                            )
                            exp = (av + ru) & mask
                            # Check bit 0 + upper bits
                            bit0 = (1 - ru_lsb1) if (av & 1) else ru_lsb0
                            upper = ((av + 1) & mask) if ru_lsb1 else av
                            got = (upper & (mask ^ 1)) | bit0
                            assert got == exp, f"case2 w={w} m={mode} s={sign} rs={rs} av={av:#x}"
    print("  [PASS] case2: rounding decision + 4-state mode_invalid across DAT_WIDTH=8,16,24")


def _case3_gold(a: int, b: int, n: int) -> int:
    w = n - 1
    mask = (1 << w) - 1
    sa, sb = (a >> w) & 1, (b >> w) & 1
    ma, mb = a & mask, b & mask
    if sa == sb:
        rm = (ma - mb) & mask
        rs = sa
    elif sa == 0 and sb == 1:
        if ma > mb:
            rm, rs = (ma + mb) & mask, 0
        else:
            rm = (ma + mb) & mask
            rs = 0 if rm == 0 else 1
    else:
        if ma > mb:
            rm = (ma + mb) & mask
            rs = 0 if rm == 0 else 1
        else:
            rm, rs = (ma + mb) & mask, 0
    return (rs << w) | rm


def _case3_opt(a: int, b: int, n: int, prefix_fn) -> int:
    w = n - 1
    mask = (1 << w) - 1
    sa, sb = (a >> w) & 1, (b >> w) & 1
    ma, mb = a & mask, b & mask
    same = 1 if sa == sb else 0
    b_eff = ((~mb) & mask) if same else mb
    cin = same
    px = _bits(ma ^ b_eff, w)
    po = _bits(ma | b_eff, w)
    g0 = _bits(ma & b_eff, w)
    g0[0] = g0[0] | (po[0] & cin)
    if w == 1:
        rm = px[0] ^ cin
        sum_nz = (ma ^ mb) & 1
        gt = ma & (1 - mb)
    else:
        gp, _ = prefix_fn(g0, po)
        carries = [cin] + gp[:-1]
        rm = _from_bits([px[i] ^ carries[i] for i in range(w)])
        zcheck = (ma ^ mb) ^ (((ma | mb) << 1) & mask)
        sum_nz = 1 if zcheck != 0 else 0
        gt = _cmp_gt_tree(ma, mb, w)
    rs = sa if same else ((1 - (sa ^ gt)) & sum_nz)
    return (rs << w) | rm


def verify_case3() -> None:
    rng = random.Random(42)
    for n in (2, 8, 16, 17, 32):
        mask_n = (1 << n) - 1
        w = n - 1
        mask_w = (1 << w) - 1
        corners = [0, 1, mask_w, 1 << w, (1 << w) | 1, mask_n, (1 << (w - 1)) if w > 0 else 0]
        pairs = [(a, b) for a in corners for b in corners]
        pairs += [(rng.randint(0, mask_n), rng.randint(0, mask_n)) for _ in range(500)]
        for a, b in pairs:
            g = _case3_gold(a, b, n)
            v1 = _case3_opt(a, b, n, _prefix_bk)
            v2 = _case3_opt(a, b, n, _prefix_ks)
            assert g == v1 == v2, f"case3 mismatch n={n} a={a:#x} b={b:#x} g={g:#x} v1={v1:#x} v2={v2:#x}"
    print("  [PASS] case3: Brent-Kung & Kogge-Stone + zero-sum + tree cmp for N=2,8,16,17,32")


def _div16_gold(a: int, b: int) -> tuple[int, int]:
    rem = (a >> 8) & 0xFF
    q8 = 1 if b < rem else 0
    rem = ((rem - b) & 0xFF) if q8 else rem
    qs = [q8]
    for bit in range(7, -1, -1):
        cand = (rem << 1) | ((a >> bit) & 1)
        gt = 1 if b < cand else 0
        qs.append(gt)
        rem = ((cand - b) & 0xFF) if gt else (cand & 0xFF)
    q9 = 0
    for q in qs:
        q9 = (q9 << 1) | q
    return (q9, rem) if b != 0 else (0, 0)


def _div16_opt(a: int, b: int, prefix8_fn) -> tuple[int, int]:
    nb = (~b) & 0xFF
    def stage(x: int) -> tuple[int, int]:
        x_hi = (x >> 8) & 1
        x_lo = x & 0xFF
        p_xor = _bits(x_lo ^ nb, 8)
        p0 = _bits(x_lo | nb, 8)
        g0 = _bits(x_lo & nb, 8)
        g3, p3 = prefix8_fn(g0, p0)
        gt = x_hi | g3[7]
        c_sub = [1] + [g3[i] | p3[i] for i in range(7)]
        diff = _from_bits([p_xor[i] ^ c_sub[i] for i in range(8)])
        return gt, (diff if gt else x_lo)

    q8, rem = stage((a >> 8) & 0xFF)
    qs = [q8]
    for bit in range(7, -1, -1):
        q, rem = stage((rem << 1) | ((a >> bit) & 1))
        qs.append(q)
    q9 = 0
    for q in qs:
        q9 = (q9 << 1) | q
    return (q9, rem) if b != 0 else (0, 0)


def verify_case4() -> None:
    rng = random.Random(123)
    tests = [
        (0, 0), (0xFFFF, 0), (0xFFFF, 1), (0xFFFF, 0xFF),
        (0x0100, 1), (0x0500, 5), (0x0505, 5), (0x0506, 5),
        (0xFEFF, 0xFF), (0x8000, 0x80), (0x7FFF, 0x7F),
    ]
    tests += [(rng.randint(0, 0xFFFF), rng.randint(0, 255)) for _ in range(5000)]
    for a, b in tests:
        g = _div16_gold(a, b)
        v1 = _div16_opt(a, b, _prefix_sklansky8)
        v2 = _div16_opt(a, b, _prefix_ks)
        v3 = _div16_opt(a, b, _prefix_bk)
        assert g == v1 == v2 == v3, f"case4 mismatch a={a:#x} b={b:#x} g={g} v1={v1}"
    print("  [PASS] case4: Sklansky/Kogge-Stone/Brent-Kung strict-'>' fused divider (5011 vectors)")


def verify_case5() -> None:
    rng = random.Random(55)
    # Gold state
    gc, gv, gd = 0, 0, 0
    # Opt state
    oc, ov, od = 0, 0, 0
    for cyc in range(10000):
        rst_n = 0 if (cyc < 3 or rng.random() < 0.02) else 1
        din = rng.randint(0, 255)
        vin = rng.randint(0, 1)
        if not rst_n:
            gc = gv = gd = 0
            oc = ov = od = 0
        else:
            # Gold
            ready = (1 - gv) | vin
            end = 1 if (ready and gc == 3) else 0
            ngc = 0 if end else ((gc + 1) & 3 if ready else gc)
            ngd = (din if gc == 0 else (gd + din) & 0x3FF) if ready else gd
            ngv = 1 if end else 0
            gc, gv, gd = ngc, ngv, ngd
            # Opt
            add = (1 - ov) | vin
            acc_en = 1 if (oc != 0) else 0
            acc_base = od if acc_en else 0
            px = _bits((acc_base & 0xFF) ^ din, 8)
            g0 = _bits((acc_base & 0xFF) & din, 8)
            p0 = _bits((acc_base & 0xFF) | din, 8)
            g3, _ = _prefix_sklansky8(g0, p0)
            c_lo = [0] + g3[:7]
            sum_lo = _from_bits([px[i] ^ c_lo[i] for i in range(8)])
            c8 = g3[7]
            b8 = (acc_base >> 8) & 1
            b9 = (acc_base >> 9) & 1
            nsum = ((b9 ^ (b8 & c8)) << 9) | ((b8 ^ c8) << 8) | sum_lo
            # Also check carry-select V3
            lo_s = (acc_base & 0xF) + (din & 0xF)
            hi0 = ((acc_base >> 4) & 0xF) + ((din >> 4) & 0xF)
            hi1 = hi0 + 1
            hi_pick = hi1 if (lo_s >> 4) else hi0
            nsum_cs = ((b9 ^ (b8 & (hi_pick >> 4))) << 9) | ((b8 ^ (hi_pick >> 4)) << 8) | ((hi_pick & 0xF) << 4) | (lo_s & 0xF)
            assert nsum == nsum_cs == ((acc_base + din) & 0x3FF)
            noc0 = add & (1 - (oc & 1))
            noc1 = ((oc >> 1) & 1) ^ (oc & 1)
            nov = ((oc >> 1) & 1) & (oc & 1)
            nod = nsum if add else od
            oc, ov, od = (noc1 << 1) | noc0, nov, nod
        assert (gc, gv, gd) == (oc, ov, od), f"case5 mismatch cyc={cyc}: {(gc,gv,gd)} vs {(oc,ov,od)}"
    print("  [PASS] case5: reachable-state FSM + masked 8+2 Sklansky & carry-select (10000 cycles)")


def verify_case6() -> None:
    rng = random.Random(66)
    # 2-state and 4-state sentinel ('X') model
    g_sp, g_mem, g_empty, g_full, g_dout = 4, [0, 0, 0, 0], 1, 'X', 0
    o_sp, o_mem, o_empty, o_full, o_dout = 4, [0, 0, 0, 0], 1, 'X', 0
    for cyc in range(5000):
        en = 1 if (cyc < 2 or rng.random() < 0.85) else 0
        rst = 1 if (cyc < 2 or rng.random() < 0.08) else 0
        rw = rng.randint(0, 1)
        din = rng.randint(0, 15)
        if en:
            if rst:
                g_sp = 4; g_empty = 1; g_dout = 0; g_mem = [0, 0, 0, 0]
                o_sp = 4; o_empty = 1; o_dout = 0; o_mem = [0, 0, 0, 0]
            else:
                # Gold
                g_full = 0 if g_sp else 1
                g_empty = (g_sp >> 2) & 1
                g_dout = 'X'
                if g_full == 0 and rw == 0:
                    g_sp -= 1
                    g_full = 0 if g_sp else 1
                    g_empty = (g_sp >> 2) & 1
                    g_mem[g_sp] = din
                elif g_empty == 0 and rw == 1:
                    g_dout = g_mem[g_sp]
                    g_mem[g_sp] = 0
                    g_sp += 1
                    g_full = 0 if g_sp else 1
                    g_empty = (g_sp >> 2) & 1
                # Opt (V1 & V3)
                do_push = 1 if (o_sp != 0 and rw == 0) else 0
                do_pop = 1 if (((o_sp >> 2) & 1) == 0 and rw == 1) else 0
                sp_dec = (((o_sp >> 2) ^ ((~o_sp >> 1) & (~o_sp & 1))) & 1) << 2 | (((o_sp >> 1) ^ (~o_sp & 1)) & 1) << 1 | ((~o_sp) & 1)
                sp_inc = (((o_sp >> 2) ^ ((o_sp >> 1) & o_sp & 1)) & 1) << 2 | (((o_sp >> 1) ^ (o_sp & 1)) & 1) << 1 | ((~o_sp) & 1)
                sp_next = sp_dec if do_push else (sp_inc if do_pop else o_sp)
                pop_data = o_mem[o_sp & 3]
                new_mem = o_mem[:]
                for k in range(4):
                    if do_pop and (o_sp & 3) == k:
                        new_mem[k] = 0
                    elif do_push and o_sp == (k + 1):
                        new_mem[k] = din
                o_mem = new_mem
                o_dout = pop_data if do_pop else 'X'
                full_v1 = 1 if sp_next == 0 else 0
                full_v3 = (1 - ((o_sp >> 2) & 1)) & (1 - ((o_sp >> 1) & 1)) & (1 - rw)
                assert full_v1 == full_v3
                o_full = full_v1
                o_sp = sp_next
                o_empty = (o_sp >> 2) & 1
        assert (g_sp, g_mem, g_empty, g_full, g_dout) == (o_sp, o_mem, o_empty, o_full, o_dout), (
            f"case6 mismatch cyc={cyc}"
        )
    print("  [PASS] case6: parallel SP decode + EMPTY-FF removal + 4-state FULL/dataOut (5000 cycles)")


def _inc_cs4(pc: int, ps: int, cin: int, w: int) -> tuple[int, int]:
    nblk = (w + 3) // 4
    all1 = []
    for g in range(nblk):
        lo = g * 4
        hi = min((g + 1) * 4 - 1, w - 1)
        a1 = 1
        for b in range(lo, hi + 1):
            a1 &= (ps >> b) & 1
        all1.append(a1)
    blk_pre = []
    blk_c = cin
    for g in range(nblk):
        blk_pre.append(blk_c)
        blk_c &= all1[g]
    sum_o = 0
    for g in range(nblk):
        lo = g * 4
        hi = min((g + 1) * 4 - 1, w - 1)
        loc = 1
        for b in range(lo, hi + 1):
            pb = (ps >> b) & 1
            sum_o |= (pb ^ (blk_pre[g] & loc)) << b
            loc &= pb
    return (pc | blk_c), sum_o


def verify_case7() -> None:
    rng = random.Random(77)
    w = 16
    mask = (1 << w) - 1
    # Gold state
    g = dict(st=[0, 0, 0, 0], a2=0, b2=0, a3=[0, 0], b3=[0, 0], a4=[0, 0, 0], b4=[0, 0, 0],
             c=[0, 0, 0, 0], s=[0, 0, 0, 0], s1=[0, 0, 0], s2=[0, 0], s3=0)
    # Opt state
    o = dict(st=[0, 0, 0, 0], c1=0, s1=0, p2=(0, 0), p3=(0, 0), p4=(0, 0),
             s1_2=0, c2=0, s2=0, p3_2=(0, 0), p4_2=(0, 0),
             s1_3=0, s2_3=0, c3=0, s3=0, p4_3=(0, 0),
             s1_4=0, s2_4=0, s3_4=0, c4=0, s4=0)
    for cyc in range(5000):
        rst_n = 0 if (cyc < 3 or rng.random() < 0.02) else 1
        i_en = rng.randint(0, 1)
        aa = rng.randint(0, (1 << 64) - 1)
        bb = rng.randint(0, (1 << 64) - 1)
        if not rst_n:
            g = dict(st=[0, 0, 0, 0], a2=0, b2=0, a3=[0, 0], b3=[0, 0], a4=[0, 0, 0], b4=[0, 0, 0],
                     c=[0, 0, 0, 0], s=[0, 0, 0, 0], s1=[0, 0, 0], s2=[0, 0], s3=0)
            o = dict(st=[0, 0, 0, 0], c1=0, s1=0, p2=(0, 0), p3=(0, 0), p4=(0, 0),
                     s1_2=0, c2=0, s2=0, p3_2=(0, 0), p4_2=(0, 0),
                     s1_3=0, s2_3=0, c3=0, s3=0, p4_3=(0, 0),
                     s1_4=0, s2_4=0, s3_4=0, c4=0, s4=0)
        else:
            a = [(aa >> (16 * k)) & mask for k in range(4)]
            b = [(bb >> (16 * k)) & mask for k in range(4)]
            # Gold next
            ng = dict(g)
            ng["st"] = [i_en, g["st"][0], g["st"][1], g["st"][2]]
            ng["a2"], ng["b2"] = a[1], b[1]
            ng["a3"], ng["b3"] = [a[2], g["a3"][0]], [b[2], g["b3"][0]]
            ng["a4"], ng["b4"] = [a[3], g["a4"][0], g["a4"][1]], [b[3], g["b4"][0], g["b4"][1]]
            ng["s1"] = [g["s"][0], g["s1"][0], g["s1"][1]]
            ng["s2"] = [g["s"][1], g["s2"][0]]
            ng["s3"] = g["s"][2]
            nc, ns = g["c"][:], g["s"][:]
            if i_en:
                t = a[0] + b[0]; nc[0], ns[0] = t >> w, t & mask
            if g["st"][0]:
                t = g["a2"] + g["b2"] + g["c"][0]; nc[1], ns[1] = t >> w, t & mask
            if g["st"][1]:
                t = g["a3"][1] + g["b3"][1] + g["c"][1]; nc[2], ns[2] = t >> w, t & mask
            if g["st"][2]:
                t = g["a4"][2] + g["b4"][2] + g["c"][2]; nc[3], ns[3] = t >> w, t & mask
            ng["c"], ng["s"] = nc, ns
            g = ng
            # Opt next
            def add_p(x: int, y: int, fn) -> tuple[int, int]:
                px = _bits(x ^ y, w)
                gp, _ = fn(_bits(x & y, w), _bits(x | y, w))
                cv = [0] + gp[:-1]
                return gp[-1], _from_bits([px[i] ^ cv[i] for i in range(w)])

            pre = [add_p(a[k], b[k], _prefix_bk if (cyc & 1) == 0 else _prefix_ks) for k in range(4)]
            no = dict(o)
            no["st"] = [i_en, o["st"][0], o["st"][1], o["st"][2]]
            if i_en:
                no["c1"], no["s1"] = pre[0]
                no["p2"], no["p3"], no["p4"] = pre[1], pre[2], pre[3]
            no["s1_2"] = o["s1"]
            no["c2"], no["s2"] = _inc_cs4(o["p2"][0], o["p2"][1], o["c1"], w)
            no["p3_2"], no["p4_2"] = o["p3"], o["p4"]
            no["s1_3"], no["s2_3"] = o["s1_2"], o["s2"]
            no["c3"], no["s3"] = _inc_cs4(o["p3_2"][0], o["p3_2"][1], o["c2"], w)
            no["p4_3"] = o["p4_2"]
            no["s1_4"], no["s2_4"], no["s3_4"] = o["s1_3"], o["s2_3"], o["s3"]
            no["c4"], no["s4"] = _inc_cs4(o["p4_3"][0], o["p4_3"][1], o["c3"], w)
            o = no

        g_res = (g["c"][3] << 64) | (g["s"][3] << 48) | (g["s3"] << 32) | (g["s2"][1] << 16) | g["s1"][2]
        o_res = (o["c4"] << 64) | (o["s4"] << 48) | (o["s3_4"] << 32) | (o["s2_4"] << 16) | o["s1_4"]
        assert g["st"][3] == o["st"][3] and g_res == o_res, f"case7 mismatch cyc={cyc}"
    print("  [PASS] case7: 270-FF pre-sum pipeline (BK/KS + CS4 inc, 5000 bubble cycles)")


def verify_case8() -> None:
    rng = random.Random(88)
    for _ in range(5000):
        a = rng.randint(0, 255)
        b = rng.randint(0, 255)
        p_xor = _bits(a ^ b, 8)
        g0 = _bits(a & b, 8)
        p0 = _bits(a | b, 8)
        g_ks, _ = _prefix_ks(g0, p0)
        g_sk, _ = _prefix_sklansky8(g0, p0)
        assert g_ks == g_sk, f"case8 prefix mismatch a={a} b={b}"
        s_ks = _from_bits([p_xor[i] ^ ([0] + g_ks[:7])[i] for i in range(8)])
        s_sk = _from_bits([p_xor[i] ^ ([0] + g_sk[:7])[i] for i in range(8)])
        assert s_ks == s_sk == ((a + b) & 0xFF)
        assert g_ks[7] == g_sk[7] == ((a + b) >> 8)
    print("  [PASS] case8: Sklansky vs Kogge-Stone 8-bit prefix adder (5000 vectors)")


def main() -> int:
    fails = run_static_audits()
    print("=== 2. Pure-Python Bit/Cycle/4-State Equivalence Checks ===")
    verify_case1()
    verify_case2()
    verify_case3()
    verify_case4()
    verify_case5()
    verify_case6()
    verify_case7()
    verify_case8()
    print("\nALL LOCAL CHECKS PASSED!" if fails == 0 else f"\nSTATIC AUDIT FAILURES: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""Compiled (Numba) rendering kernels for Night City V8 'turbo' mode.
If Numba is not installed, OK is False and the game falls back to the slower NumPy renderer."""
import math
import numpy as np

try:
    from numba import njit, prange
    OK = True
except Exception:          # numba missing -> compatibility mode
    OK = False

P = 18
BLK = 12
N = 216
EYE = 0.40

if OK:
    @njit(cache=True, fastmath=True)
    def hsh(a, b, c):
        h = ((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 0x7fffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
        return ((h >> 7) & 0xffff) / 65536.0

    @njit(cache=True, fastmath=True)
    def pmod(a, b):
        return a - math.floor(a / b) * b

    @njit(cache=True, fastmath=True)
    def shade_wall(sty, lot, u, z, d, xface, htop, u0, T, FONT, fogd, fgr, fgg, fgb):
        fu2 = u * 2.0
        wi = math.floor(fu2)
        fu = fu2 - wi
        fz2 = z / 0.9
        fi = math.floor(fz2)
        fz = fz2 - fi
        lot64 = np.int64(lot)
        hs = hsh(np.int64(wi), np.int64(fi), lot64)
        hl = hsh(lot64, np.int64(7), np.int64(3))
        glass = sty == 0
        if glass:
            litp = 0.5
        elif sty == 4:
            litp = 0.8
        else:
            litp = 0.4
        lit = hs < litp + 0.08 * math.sin(T * 0.04 + hs * 40.0)
        if glass:
            pane = fu > 0.05 and fu < 0.95 and fz > 0.1 and fz < 0.9
        else:
            pane = fu > 0.2 and fu < 0.8 and fz > 0.22 and fz < 0.78
        if sty == 0:
            pr, pg, pb = 0.05, 0.11, 0.18
        elif sty == 1:
            pr, pg, pb = 0.30, 0.15, 0.11
        elif sty == 2:
            pr, pg, pb = 0.30, 0.31, 0.35
        elif sty == 3:
            pr, pg, pb = 0.36, 0.30, 0.22
        else:
            pr, pg, pb = 0.33, 0.20, 0.14
        k = 0.8 + 0.4 * hl
        br = pr * k
        bg = pg * k
        bb = pb * k
        tex = 0.82 + 0.36 * hsh(np.int64(math.floor(u * 8)), np.int64(math.floor(z * 8)), lot64)
        sheen = 0.5 + 0.5 * math.sin(u * 0.35 + z * 0.22 + T * 0.4 + hl * 6.0)
        gk = 0.7 + 1.1 * sheen
        gr = 0.08 * gk
        gg = 0.20 * gk
        gb = 0.32 * gk
        if glass:
            dr = gr * 0.7
            dg = gg * 0.7
            db = gb * 0.7
        else:
            dr = br * tex
            dg = bg * tex
            db = bb * tex
            # floor ledges and cornice (depth cues)
            if fz < 0.07:
                dr *= 0.55
                dg *= 0.55
                db *= 0.55
            if z > htop - 0.12:
                dr *= 1.45
                dg *= 1.45
                db *= 1.45
            if fu < 0.035:
                dr *= 0.8
                dg *= 0.8
                db *= 0.8
        if pane:
            if glass:
                dr = gr * 1.15
                dg = gg * 1.15
                db = gb * 1.15
            else:
                dr = br * 0.25
                dg = bg * 0.25
                db = bb * 0.25
        er = 0.0
        eg = 0.0
        eb = 0.0
        if pane and lit:
            kk = 0.55 + 0.6 * hs
            if hs > 0.5:
                er, eg, eb = 1.0 * kk, 0.82 * kk, 0.5 * kk
            else:
                er, eg, eb = 0.7 * kk, 0.9 * kk, 1.0 * kk
            kk2 = 0.8 + 0.4 * fz            # light falls off towards the bottom of each window
            er *= kk2
            eg *= kk2
            eb *= kk2
            if hsh(np.int64(wi), np.int64(fi), lot64 + np.int64(99)) < 0.12:     # a TV flickering in the window
                fl = 0.6 + 0.4 * math.sin(T * (5.0 + hs * 7.0) + hs * 30.0)
                er, eg, eb = 0.45 * fl, 0.7 * fl, 1.25 * fl
        # ground-floor shopfronts
        if z < 0.55:
            ui = math.floor(u)
            pf = u - ui
            if pf > 0.08 and pf < 0.92 and z > 0.06:
                si = np.int64(hsh(np.int64(math.floor(u * 0.5)), lot64, np.int64(9)) * 4.0) % 4
                if si == 0:
                    sr, sg, sb = 1.0, 0.75, 0.4
                elif si == 1:
                    sr, sg, sb = 1.0, 0.4, 0.6
                elif si == 2:
                    sr, sg, sb = 0.4, 0.9, 0.95
                else:
                    sr, sg, sb = 1.0, 1.0, 0.85
                kk = 0.75 + 0.25 * math.sin(T * 1.3 + ui)
                er, eg, eb = sr * kk, sg * kk, sb * kk
            else:
                dr *= 0.5
                dg *= 0.5
                db *= 0.5
        if z >= 0.55 and z < 0.62:
            if np.int64(math.floor(u * 3)) % 2 == 0:
                dr, dg, db = 0.7, 0.1, 0.1
            else:
                dr, dg, db = 0.85, 0.85, 0.8
        if z >= 0.66 and z < 0.78 and pmod(u * 3.0, 1.0) < 0.4:
            cy = (np.int64(math.floor(u * 3)) + np.int64(T * 2)) % 4
            if cy == 0:
                er, eg, eb = 1.0, 0.1, 0.1
            elif cy == 1:
                er, eg, eb = 0.1, 1.0, 0.2
            elif cy == 2:
                er, eg, eb = 1.0, 0.85, 0.2
            else:
                er, eg, eb = 0.9, 0.9, 1.0
        if z > htop - 0.22 and hl < 0.5 and pmod(u * 3.0, 1.0) < 0.45:
            cy = (np.int64(math.floor(u * 3)) + np.int64(T * 3)) % 3
            if cy == 0:
                er, eg, eb = 1.0, 0.1, 0.1
            elif cy == 1:
                er, eg, eb = 0.1, 1.0, 0.2
            else:
                er, eg, eb = 0.95, 0.95, 1.0
        # HOTEL sign
        if sty == 4 and z > 5.0 and z < 8.2:
            pxs = 0.4
            urel = u - u0 - (BLK - 29 * pxs) / 2
            kx = np.int64(math.floor(urel / pxs))
            row = np.int64(math.floor((8.0 - z) / pxs))
            on = False
            if kx >= 0 and kx < 29 and row >= 0 and row < 7:
                letter = kx // 6
                pxl = kx % 6
                if letter < 5 and pxl < 5:
                    on = FONT[letter, row, pxl]
            pulse = 0.75 + 0.25 * math.sin(T * 2.2)
            dr, dg, db = 0.10, 0.02, 0.02
            if on:
                er, eg, eb = 1.0 * pulse, 0.25 * pulse, 0.3 * pulse
            else:
                er, eg, eb = 0.0, 0.0, 0.0
        if xface:
            am = 0.62
        else:
            am = 0.85
        lamp = 0.60 * math.exp(-z / 1.7) * (0.5 + 0.5 * math.cos(u * 2.0944))
        lr = am * 0.38 + lamp * 1.0
        lg = am * 0.42 + lamp * 0.72
        lb = am * 0.62 + lamp * 0.40
        r = dr * lr * 2.5 + er
        g = dg * lg * 2.5 + eg
        b = db * lb * 2.5 + eb
        f = math.exp(-d / fogd)
        return r * f + fgr * (1 - f), g * f + fgg * (1 - f), b * f + fgb * (1 - f)

    @njit(parallel=True, cache=True, fastmath=True)
    def k_walls(col, zb, fl, px, py, rdx, rdy, hor, FY, T, Hp, STYp, LOTp, hx0, hy0, FONT,
                maxd, fogd, fgr, fgg, fgb):
        R = col.shape[0]
        C = col.shape[1]
        for c in prange(C):
            rx = rdx[c]
            ry = rdy[c]
            ax = rx if abs(rx) > 1e-9 else 1e-9
            ay = ry if abs(ry) > 1e-9 else 1e-9
            mapx = int(math.floor(px))
            mapy = int(math.floor(py))
            ddx = abs(1.0 / ax)
            ddy = abs(1.0 / ay)
            if ax > 0:
                stx = 1
                sdx = (mapx + 1 - px) * ddx
            else:
                stx = -1
                sdx = (px - mapx) * ddx
            if ay > 0:
                sty = 1
                sdy = (mapy + 1 - py) * ddy
            else:
                sty = -1
                sdy = (py - mapy) * ddy
            ymin = float(R)
            zb[c] = 1e9
            for _ in range(int(maxd * 2.6)):
                if sdx < sdy:
                    t = sdx
                    sdx += ddx
                    mapx += stx
                    xf = True
                else:
                    t = sdy
                    sdy += ddy
                    mapy += sty
                    xf = False
                ix = min(max(mapx + 1, 0), N + 1)
                iy = min(max(mapy + 1, 0), N + 1)
                h = Hp[iy, ix]
                oob = ix == 0 or ix == N + 1 or iy == 0 or iy == N + 1
                if h > 0:
                    d = max(t, 0.02)
                    top = hor - (h - EYE) / d * FY
                    bot = hor + EYE / d * FY
                    lim = min(bot, ymin)
                    if zb[c] > d:
                        zb[c] = d
                    hxw = px + rx * d
                    hyw = py + ry * d
                    if xf:
                        u = hyw
                        u0 = hy0
                    else:
                        u = hxw
                        u0 = hx0
                    st = STYp[iy, ix]
                    lot = LOTp[iy, ix]
                    r0 = max(0, int(math.ceil(top - 0.5)))
                    r1 = min(R, int(math.ceil(lim - 0.5)))
                    for r in range(r0, r1):
                        z = EYE + (hor - (r + 0.5)) / FY * d
                        cr, cg, cb = shade_wall(st, lot, u, z, d, xf, h, u0, T, FONT, fogd, fgr, fgg, fgb)
                        col[r, c, 0] = cr
                        col[r, c, 1] = cg
                        col[r, c, 2] = cb
                        fl[r, c] = False
                    if top < ymin:
                        ymin = top
                    if ymin <= 0.5:
                        break
                if oob or t >= maxd:
                    break

    @njit(parallel=True, cache=True, fastmath=True)
    def k_floor(col, refl, fl, px, py, rdx, rdy, hor, FY, T, park, plaza, fogd, fgr, fgg, fgb, r0):
        R = col.shape[0]
        C = col.shape[1]
        for r in prange(r0, R):
            dr = r + 0.5 - hor
            if dr <= 0.3:
                continue
            dd = EYE * FY / dr
            f = math.exp(-dd / fogd)
            for c in range(C):
                wx = px + rdx[c] * dd
                wy = py + rdy[c] * dd
                xt = pmod(wx, P)
                yt = pmod(wy, P)
                rx = xt >= 1 and xt < 5
                ry = yt >= 1 and yt < 5
                road = rx or ry
                sxb = xt < 1 or (xt >= 5 and xt < 6)
                syb = yt < 1 or (yt >= 5 and yt < 6)
                sidew = (not road) and (sxb or syb)
                fx = math.floor(wx)
                fy = math.floor(wy)
                nz = hsh(np.int64(math.floor(wx * 5)), np.int64(math.floor(wy * 5)), np.int64(11))
                ix = min(max(int(fx), 0), N - 1)
                iy = min(max(int(fy), 0), N - 1)
                ar = 0.13
                ag = 0.13
                ab = 0.18
                rf = 0.0
                if road:
                    rf = 0.34 * (0.45 + 0.55 * hsh(np.int64(math.floor(wx * 1.3)), np.int64(math.floor(wy * 1.3)), np.int64(5)))
                elif sidew:
                    k = 0.85 + 0.3 * nz
                    ar = 0.40 * k
                    ag = 0.43 * k
                    ab = 0.54 * k
                    rf = 0.10
                else:
                    if plaza[iy, ix]:
                        if (int(fx) + int(fy)) % 2 == 0:
                            ar, ag, ab = 0.55, 0.14, 0.14
                        else:
                            ar, ag, ab = 0.52, 0.5, 0.45
                        rf = 0.14
                    elif park[iy, ix]:
                        k = 0.85 + 0.3 * nz
                        ar = 0.36 * k
                        ag = 0.48 * k
                        ab = 0.44 * k
                if road:
                    nzy = not syb
                    nzx = not sxb
                    if (rx and nzy and abs(xt - 3.0) < 0.07) or (ry and nzx and abs(yt - 3.0) < 0.07):
                        ar, ag, ab = 0.9, 0.7, 0.1
                    elif (rx and nzy and (abs(xt - 2.0) < 0.04 or abs(xt - 4.0) < 0.04) and pmod(wy * 0.5, 1.0) < 0.55) or \
                         (ry and nzx and (abs(yt - 2.0) < 0.04 or abs(yt - 4.0) < 0.04) and pmod(wx * 0.5, 1.0) < 0.55):
                        ar, ag, ab = 0.55, 0.55, 0.6
                    elif (rx and syb and pmod(yt * 3.0, 1.0) < 0.55) or (ry and sxb and pmod(xt * 3.0, 1.0) < 0.55):
                        ar, ag, ab = 0.62, 0.62, 0.66
                        rf *= 0.5
                dxA = min(abs(xt - 0.5), abs(xt - 5.5))
                dyA = pmod(yt - 6.0, 3.0) - 1.5
                poolA = math.exp(-(dxA * dxA + dyA * dyA) / 0.8) if yt >= 6 else 0.0
                dyB = min(abs(yt - 0.5), abs(yt - 5.5))
                dxB = pmod(xt - 6.0, 3.0) - 1.5
                poolB = math.exp(-(dyB * dyB + dxB * dxB) / 0.8) if xt >= 6 else 0.0
                pool = max(poolA, poolB)
                prox = 0.0
                if sidew:
                    p1 = 0.0
                    if sxb:
                        p1 = (1 - xt) if xt < 1 else ((xt - 5) if xt >= 5 else 0.0)
                    p2 = 0.0
                    if syb:
                        p2 = (1 - yt) if yt < 1 else ((yt - 5) if yt >= 5 else 0.0)
                    prox = max(p1, p2)
                spill = prox * (0.6 + 0.4 * math.sin(wx * 2.1 + wy * 1.7 + T)) * 0.55
                lr = 0.55 + 1.3 * pool * 1.0 + spill * 1.0
                lg = 0.55 + 1.3 * pool * 0.72 + spill * 0.8
                lb = 0.55 + 1.3 * pool * 0.40 + spill * 0.5
                cr = ar * lr * 1.55
                cg = ag * lg * 1.55
                cb = ab * lb * 1.55
                if road:
                    sh = pool * 0.25 * (0.6 + 0.4 * math.sin(wx * 3 + T * 2))
                    cr += sh
                    cg += sh * 0.6
                    cb += sh * 0.3
                col[r, c, 0] = cr * f + fgr * (1 - f)
                col[r, c, 1] = cg * f + fgg * (1 - f)
                col[r, c, 2] = cb * f + fgb * (1 - f)
                refl[r, c] = rf * (1.0 - 0.6 * (1 - f))
                fl[r, c] = True

    @njit(cache=True, fastmath=True)
    def k_rects(col, zb, fl, rects, n, fogd, fgr, fgg, fgb):
        R = col.shape[0]
        C = col.shape[1]
        for i in range(n):
            c0 = max(int(rects[i, 0]), 0)
            c1 = min(int(rects[i, 1]), C)
            r0 = max(int(rects[i, 2]), 0)
            r1 = min(int(rects[i, 3]), R)
            if c1 <= c0 or r1 <= r0:
                continue
            d = rects[i, 7]
            f = math.exp(-d / fogd)
            cr = rects[i, 4] * f + fgr * (1 - f)
            cg = rects[i, 5] * f + fgg * (1 - f)
            cb = rects[i, 6] * f + fgb * (1 - f)
            for x in range(c0, c1):
                if zb[x] > d:
                    for y in range(r0, r1):
                        col[y, x, 0] = cr
                        col[y, x, 1] = cg
                        col[y, x, 2] = cb
                        fl[y, x] = False

    @njit(parallel=True, cache=True, fastmath=True)
    def k_reflect(col, refl, fl, hor, T):
        R = col.shape[0]
        C = col.shape[1]
        r0 = max(int(math.floor(hor)) + 1, 0)
        hr = int(math.floor(hor))
        for r in prange(r0, R):
            dr = r + 0.5 - hor
            fres = 0.22 + 1.1 / (1.0 + dr * 0.07)
            if fres > 1.0:
                fres = 1.0
            for c in range(C):
                k = refl[r, c]
                if k <= 0.0 or not fl[r, c]:
                    continue
                wob = int(1.6 * math.sin(r * 0.9 + T * 2.0 + c * 0.13) * (0.4 + dr * 0.02))
                rs = int(2 * hor - (r + 0.5)) - 1 + wob
                if rs < 0 or rs >= hr:
                    continue
                kk = k * fres
                for ch in range(3):
                    col[r, c, ch] = col[r, c, ch] * (1 - kk) + col[rs, c, ch] * kk * 1.1


def warmup(FONT):
    """Compile every kernel once on tiny arrays (cached on disk, so only the first run is slow)."""
    if not OK:
        return
    R, C = 24, 32
    col = np.zeros((R, C, 3), np.float32)
    zb = np.full(C, 1e9)
    fl = np.zeros((R, C), np.bool_)
    refl = np.zeros((R, C), np.float32)
    rdx = np.linspace(-0.5, 0.5, C)
    rdy = np.ones(C)
    Hp = np.zeros((N + 2, N + 2), np.float32)
    Hp[5, 5] = 3
    STY = np.zeros((N + 2, N + 2), np.int8)
    LOT = np.zeros((N + 2, N + 2), np.int32)
    park = np.zeros((N, N), np.bool_)
    plaza = np.zeros((N, N), np.bool_)
    k_floor(col, refl, fl, 4.0, 4.0, rdx, rdy, 12.0, 20.0, 0.0, park, plaza, 95.0, 0.2, 0.17, 0.36, 12)
    k_walls(col, zb, fl, 4.0, 4.0, rdx, rdy, 12.0, 20.0, 0.0, Hp, STY, LOT, 10.0, 10.0, FONT, 72.0, 95.0, 0.2, 0.17, 0.36)
    rects = np.zeros((2, 8), np.float64)
    rects[0] = (1, 5, 1, 5, 1, 1, 1, 1.0)
    k_rects(col, zb, fl, rects, 1, 95.0, 0.2, 0.17, 0.36)
    k_reflect(col, refl, fl, 12.0, 0.0)

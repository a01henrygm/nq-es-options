"""Q DATA Pro (1.43.0; 1.44.0 merges overlapping zones, adds HOD / LOD and quant targets): the TradingView script. Paste-in, plain ASCII, never changes between copies of the same version.

Four paste boxes. Every Q DATA Pro copy says which charts it belongs to (NQ / MNQ, ES / MES, or the index itself), so a box
only draws when the chart matches: NDX and QQQ levels (in NQ points) draw on NQ, SPX levels on ES, and nothing draws on the wrong chart.
"""
from __future__ import annotations

from .pro_levels import VERSION

NAME = "Q DATA Pro"
FILE = "qdata_pro_paste_in.pine"

CODE = r'''//@version=6
// Q DATA Pro __VERSION__ - paste-in levels from the Q DATA app, a box per symbol.
// Each box only draws on its own chart: the copy says which charts it is for (for example NQ,MNQ or ES,MES).
// Layers: gamma flip, expected move 1/2/3 SD, call / put wall zones, 0DTE walls, GEX zones, the biggest GEX strikes,
// charm, vanna, activity stacks (5+), stack zones, heaviest volume, the newest volume, projected HOD / LOD and quant targets
// (playbook targets, Monte Carlo HOD / LOD), plus the live high / low of day from this chart.
// Zones that overlap (from any box, NDX and QQQ together) are merged into one zone with one label.
indicator("Q DATA Pro", "QD PRO", overlay = true, max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500)

// ---- 1. Paste boxes -----------------------------------------------------------------------------------------------------
grpP = "1. Paste levels (each box only draws on its own chart)"
txt1 = input.text_area("", "Box 1 - NDX", group = grpP, tooltip = "In Q DATA: TradingView tab > Q DATA Pro > Copy NDX. Draws on NQ / MNQ charts only.")
txt2 = input.text_area("", "Box 2 - QQQ", group = grpP, tooltip = "In Q DATA: Copy QQQ. QQQ levels come converted to NQ points, so they draw on NQ / MNQ charts only.")
txt3 = input.text_area("", "Box 3 - SPX", group = grpP, tooltip = "In Q DATA: Copy SPX. Draws on ES / MES charts only.")
txt4 = input.text_area("", "Box 4 - any other Q DATA Pro copy", group = grpP, tooltip = "A spare box: any Q DATA Pro copy. It draws only on the charts its copy names.")

// ---- 2. Layers ----------------------------------------------------------------------------------------------------------
grpL = "2. Layers"
onFL = input.bool(true, "Gamma flip", group = grpL, inline = "fl")
cFL  = input.color(#d97706, "", group = grpL, inline = "fl")
onEM = input.bool(true, "Expected move", group = grpL, inline = "em", tooltip = "The 9:30 open +/- 1, 2 and 3 SD of the day (price now before the open). No straddle.")
em1  = input.bool(true, "1 SD", group = grpL, inline = "em")
em2  = input.bool(true, "2 SD", group = grpL, inline = "em")
em3  = input.bool(true, "3 SD", group = grpL, inline = "em")
cEM1 = input.color(#4f46e5, "SD colors 1 / 2 / 3", group = grpL, inline = "emc")
cEM2 = input.color(#7c3aed, "", group = grpL, inline = "emc")
cEM3 = input.color(#be185d, "", group = grpL, inline = "emc")
onCW = input.bool(true, "Call wall zone", group = grpL, inline = "cw")
cCW  = input.color(#059669, "", group = grpL, inline = "cw")
onPW = input.bool(true, "Put wall zone", group = grpL, inline = "pw")
cPW  = input.color(#dc2626, "", group = grpL, inline = "pw")
on0  = input.bool(true, "0DTE call / put walls", group = grpL, inline = "z0")
c0C  = input.color(#0891b2, "", group = grpL, inline = "z0")
c0P  = input.color(#db2777, "", group = grpL, inline = "z0")
onGZ = input.bool(true, "GEX zones + / -", group = grpL, inline = "gz")
cGZp = input.color(#2563eb, "", group = grpL, inline = "gz")
cGZn = input.color(#7c3aed, "", group = grpL, inline = "gz")
onGS = input.bool(true, "Biggest GEX strikes", group = grpL, inline = "gs", tooltip = "Only the biggest strikes get a zone and a label; the rest are not drawn. A strike inside a wall or GEX zone is added to that zone's label instead.")
gsN  = input.int(12, "how many", minval = 0, maxval = 30, group = grpL, inline = "gs")
cGSp = input.color(#1d4ed8, "+ / -", group = grpL, inline = "gsc")
cGSn = input.color(#9333ea, "", group = grpL, inline = "gsc")
onCH = input.bool(true, "Charm buy / sell", group = grpL, inline = "ch")
cCHb = input.color(#0f766e, "", group = grpL, inline = "ch")
cCHs = input.color(#e11d48, "", group = grpL, inline = "ch")
onVA = input.bool(true, "Vanna + / -", group = grpL, inline = "va")
cVAp = input.color(#9333ea, "", group = grpL, inline = "va")
cVAn = input.color(#ca8a04, "", group = grpL, inline = "va")
onAS = input.bool(true, "Activity stacks, at least", group = grpL, inline = "as", tooltip = "Hot spots of the Activity heatmap (all measures combined). Only where at least this many measures pile up.")
asMin = input.int(5, "measures", minval = 2, maxval = 8, group = grpL, inline = "as")
cAS  = input.color(#ea580c, "", group = grpL, inline = "as")
onSZ = input.bool(true, "Stack zones (HOLD / CHOP / BREAK colors)", group = grpL, tooltip = "Stack map areas: 3+ different kinds of level in one place. Colored by the call.")
onVH = input.bool(true, "Heaviest volume strikes", group = grpL, inline = "vh")
vhN  = input.int(6, "how many", minval = 0, maxval = 6, group = grpL, inline = "vh")
cVH  = input.color(#16a34a, "", group = grpL, inline = "vh")
onVR = input.bool(true, "Newest volume strikes", group = grpL, inline = "vr", tooltip = "Where the most volume came in lately (since the snapshot about 30 minutes before the copy).")
vrN  = input.int(8, "how many", minval = 0, maxval = 8, group = grpL, inline = "vr")
cVR  = input.color(#0d9488, "", group = grpL, inline = "vr")

// ---- 3. HOD / LOD and quant targets -------------------------------------------------------------------------------------
grpH = "3. HOD / LOD and quant targets"
onDay   = input.bool(true, "High / low of day (live, from this chart)", group = grpH, inline = "dy", tooltip = "Today's real high and low, tracked bar by bar on this chart (not the delayed app data). Before the day starts it shows the previous day's as PREV HOD / PREV LOD.")
cDH     = input.color(#15803d, "", group = grpH, inline = "dy")
cDL     = input.color(#b91c1c, "", group = grpH, inline = "dy")
dayFrom = input.string("9:30 open (RTH)", "Day starts", options = ["9:30 open (RTH)", "Globex open (6 pm ET)"], group = grpH)
onHL    = input.bool(true, "Projected HOD / LOD", group = grpH, inline = "hl", tooltip = "From the app: where 50 / 80 / 95% of random-walk paths from the copy's price top out (HOD) or bottom out (LOD), with the move left in the day.")
hl50    = input.bool(true, "50%", group = grpH, inline = "hl")
hl80    = input.bool(true, "80%", group = grpH, inline = "hl")
hl95    = input.bool(true, "95%", group = grpH, inline = "hl")
cHLh    = input.color(#0891b2, "Projected HOD / LOD colors", group = grpH, inline = "hlc")
cHLl    = input.color(#db2777, "", group = grpH, inline = "hlc")
onPT    = input.bool(true, "Quant targets: playbook targets", group = grpH, inline = "pt", tooltip = "The Quant lab's gamma playbook targets (range high / middle / low in long gamma, open +/- SD in short gamma).")
cPT     = input.color(#0f766e, "", group = grpH, inline = "pt")
onMC    = input.bool(true, "Quant targets: Monte Carlo HOD / LOD", group = grpH, inline = "mc", tooltip = "The Quant lab's Monte Carlo: where 50 / 80 / 95% of simulated paths make the high / low of the day by the close.")
mc50    = input.bool(true, "50%", group = grpH, inline = "mc")
mc80    = input.bool(true, "80%", group = grpH, inline = "mc")
mc95    = input.bool(true, "95%", group = grpH, inline = "mc")
cMCh    = input.color(#15803d, "Monte Carlo HOD / LOD colors", group = grpH, inline = "mcc")
cMCl    = input.color(#b91c1c, "", group = grpH, inline = "mcc")

// ---- 4. Merging ---------------------------------------------------------------------------------------------------------
grpM = "4. Merge overlapping zones"
mergeOn  = input.bool(true, "Merge zones that overlap into one zone", group = grpM, tooltip = "Zones that overlap, from any box (NDX and QQQ together), become one zone with one label. The label lists what is inside, most important first; hover it for every level and its price.")
mergeGap = input.float(0.0, "Also merge zones closer than (points)", minval = 0.0, step = 0.25, group = grpM)
mergeMax = input.float(0.0, "Biggest merged zone (points, 0 = auto)", minval = 0.0, step = 0.25, group = grpM, tooltip = "A zone that would make the merged zone taller than this starts its own zone instead (a zone that sits fully inside is always merged). Auto: 0.15% of price (about 38 NQ points).")
mergeN   = input.int(3, "Names shown in a merged label", minval = 1, maxval = 8, group = grpM)
allLines = input.bool(true, "Line at every level inside a merged zone", group = grpM)

// ---- 5. Look ------------------------------------------------------------------------------------------------------------
grpS = "5. Look"
theme   = input.string("White chart", "Chart", options = ["White chart", "Dark chart"], group = grpS)
fillT   = input.int(82, "Zone transparency", minval = 0, maxval = 100, group = grpS)
minH    = input.float(0.0, "Smallest zone height (points, 0 = auto)", minval = 0.0, step = 0.25, group = grpS, tooltip = "Levels without their own band (flip, expected move, HOD / LOD, targets, charm, vanna) get this height. Auto: 0.025% of price (about 6 NQ points).")
gexH    = input.float(0.0, "GEX / wall zone height (points, 0 = from the strikes)", minval = 0.0, step = 0.25, group = grpS, tooltip = "0 keeps each GEX zone the size of the strikes that hold the gamma. Any other value makes every GEX and wall zone this tall.")
midLine = input.bool(true, "Line at the exact level", group = grpS)
labOn   = input.bool(true, "Labels", group = grpS, inline = "lb")
labSz   = input.string("Small", "", options = ["Tiny", "Small", "Normal"], group = grpS, inline = "lb")
labPx   = input.bool(true, "Price in labels", group = grpS, inline = "lb2")
labRd   = input.bool(true, "HOLD / CHOP / BREAK in labels", group = grpS, inline = "lb2")
labOff  = input.int(3, "Labels sit this many bars right of the last candle", minval = 0, maxval = 200, group = grpS)
labStag = input.int(20, "Labels close to the one below move this many bars further right", minval = 0, maxval = 200, group = grpS, tooltip = "Keeps labels of zones that sit close together from printing on top of each other. 0 = off.")
extBars = input.int(40, "Zones run this many bars past the last candle", minval = 1, maxval = 500, group = grpS)
startAt = input.string("When Q DATA first saw it", "Zones start", options = ["When Q DATA first saw it", "9:30 open of the data day", "Globex open (6 pm ET)"], group = grpS)
cHold   = input.color(#16a34a, "HOLD / CHOP / BREAK", group = grpS, inline = "rd")
cChop   = input.color(#ca8a04, "", group = grpS, inline = "rd")
cBreak  = input.color(#dc2626, "", group = grpS, inline = "rd")

// ---- 6. Info box --------------------------------------------------------------------------------------------------------
grpI = "6. Info box"
infoOn  = input.bool(true, "Show the info box", group = grpI)
infoPos = input.string("Top right", "Where", options = ["Top right", "Top left", "Bottom right", "Bottom left"], group = grpI)

// ---- parsing ------------------------------------------------------------------------------------------------------------
type Zn
    string lay
    float  mid
    float  lo
    float  hi
    int    st
    string rd
    float  sg
    string lab
    string tip

// one drawable zone, before merging
type Dz
    float  lo
    float  hi
    float  mid
    color  col
    int    pri
    string name
    string rd
    string tip
    int    st
    bool   ln
    int    w

chartOK(string roots) =>
    r = "," + roots + ","
    rt = syminfo.root
    tk = syminfo.ticker
    (rt != "" and str.contains(r, "," + rt + ",")) or str.contains(r, "," + tk + ",")

num(string s) =>
    v = str.tonumber(s)
    na(v) ? 0.0 : v

// Reads one box into out. Returns [ticker, roots, made, found, matches].
readBox(string raw, array<Zn> out) =>
    t = raw
    tick = ""
    roots = ""
    made = ""
    found = false
    for ln in str.split(t, "\n")
        f = str.split(ln, "|")
        n = array.size(f)
        if n >= 7 and array.get(f, 0) == "P"
            tick := array.get(f, 2)
            roots := array.get(f, 3)
            made := array.get(f, 5)
            found := true
        else if n >= 9 and array.get(f, 0) == "Z"
            array.push(out, Zn.new(array.get(f, 1), num(array.get(f, 2)), num(array.get(f, 3)), num(array.get(f, 4)), int(num(array.get(f, 5))),
                 array.get(f, 6), num(array.get(f, 7)), array.get(f, 8), n >= 10 ? array.get(f, 9) : ""))
    [tick, roots, made, found, found and chartOK(roots)]

pctOn(float a, bool p50, bool p80, bool p95) =>
    (a == 50 and p50) or (a == 80 and p80) or (a == 95 and p95)

layOn(string L, float sg, float gsCut) =>
    a = math.abs(sg)
    switch L
        "FL" => onFL
        "EM" => onEM and ((a == 1 and em1) or (a == 2 and em2) or (a == 3 and em3))
        "CW" => onCW
        "PW" => onPW
        "C0" => on0
        "P0" => on0
        "GZ" => onGZ
        "GS" => onGS and gsN > 0 and a >= gsCut
        "CH" => onCH
        "VA" => onVA
        "AS" => onAS and sg >= asMin
        "SZ" => onSZ
        "VH" => onVH and sg <= vhN
        "VR" => onVR and sg <= vrN
        "HL" => onHL and pctOn(a, hl50, hl80, hl95)
        "PT" => onPT
        "MC" => onMC and pctOn(a, mc50, mc80, mc95)
        => false

layCol(string L, float sg, string rd) =>
    a = math.abs(sg)
    switch L
        "FL" => cFL
        "EM" => a == 1 ? cEM1 : a == 2 ? cEM2 : cEM3
        "CW" => cCW
        "PW" => cPW
        "C0" => c0C
        "P0" => c0P
        "GZ" => sg > 0 ? cGZp : cGZn
        "GS" => sg > 0 ? cGSp : cGSn
        "CH" => sg > 0 ? cCHb : cCHs
        "VA" => sg > 0 ? cVAp : cVAn
        "AS" => cAS
        "SZ" => rd == "H" ? cHold : rd == "B" ? cBreak : cChop
        "VH" => cVH
        "VR" => cVR
        "HL" => sg > 0 ? cHLh : cHLl
        "PT" => cPT
        "MC" => sg > 0 ? cMCh : cMCl
        => color.gray

// Most important first: the first member's color, read and name lead a merged zone.
layPri(string L) =>
    switch L
        "CW" => 0
        "PW" => 0
        "C0" => 1
        "P0" => 1
        "FL" => 2
        "GZ" => 4
        "GS" => 5
        "HL" => 6
        "MC" => 7
        "PT" => 8
        "SZ" => 9
        "AS" => 10
        "CH" => 11
        "VA" => 12
        "EM" => 13
        "VH" => 14
        "VR" => 15
        => 16

isGex(string L) =>
    L == "CW" or L == "PW" or L == "C0" or L == "P0" or L == "GZ" or L == "GS"

isLine(string L) =>
    L == "EM" or L == "FL" or L == "HL" or L == "PT" or L == "MC"

readWord(string rd) =>
    rd == "H" ? "HOLD" : rd == "C" ? "CHOP" : rd == "B" ? "BREAK" : ""

// The biggest-strike cut: the gsN-th biggest |GEX %| among this box's strikes.
gsCutOf(array<Zn> zs) =>
    a = array.new_float()
    for z in zs
        if z.lay == "GS"
            array.push(a, math.abs(z.sg))
    float cut = 1e9
    if array.size(a) > 0 and gsN > 0
        array.sort(a, order.descending)
        cut := array.get(a, math.min(gsN, array.size(a)) - 1)
    cut

dayStart(int dataMs, bool globex) =>
    y = year(dataMs, "America/New_York")
    m = month(dataMs, "America/New_York")
    d = dayofmonth(dataMs, "America/New_York")
    globex ? timestamp("America/New_York", y, m, d, 18, 0) - 86400000 : timestamp("America/New_York", y, m, d, 9, 30)

px(float v) =>
    str.tostring(v, "#,###.##")

// ---- live high / low of day, from this chart -----------------------------------------------------------------------------
rthNow  = not na(time(timeframe.period, "0930-1600", "America/New_York"))
rthMode = dayFrom == "9:30 open (RTH)"
newDay  = rthMode ? (rthNow and not rthNow[1]) : session.isfirstbar
var float dHi = na
var float dLo = na
var int   dSt = na
var int   dDay = na
if newDay
    dHi := high
    dLo := low
    dSt := time
    dDay := dayofmonth(time, "America/New_York")
else if not na(dHi) and (not rthMode or rthNow)
    dHi := math.max(dHi, high)
    dLo := math.min(dLo, low)

// ---- drawing ------------------------------------------------------------------------------------------------------------
var array<box>   bxs = array.new<box>()
var array<line>  lns = array.new<line>()
var array<label> lbs = array.new<label>()
var table info = na
plot(na, "Q DATA Pro", display = display.none)

dark = theme == "Dark chart"
sz = labSz == "Tiny" ? size.tiny : labSz == "Normal" ? size.normal : size.small

// Turns one box's levels into drawable zones (only the ones switched on). tag goes in front of every name (for example QQQ).
collect(array<Zn> zs, string tag, array<Dz> all) =>
    cut = gsCutOf(zs)
    autoH = minH > 0 ? minH : close * 0.00025
    int n = 0
    for z in zs
        if layOn(z.lay, z.sg, cut) and z.mid > 0
            lo = z.lo
            hi = z.hi
            if isGex(z.lay) and gexH > 0
                lo := z.mid - gexH / 2
                hi := z.mid + gexH / 2
            if hi <= lo or lo <= 0
                lo := z.mid - autoH / 2
                hi := z.mid + autoH / 2
            int st = z.st
            if startAt == "9:30 open of the data day"
                st := dayStart(z.st, false)
            else if startAt == "Globex open (6 pm ET)"
                st := dayStart(z.st, true)
            st := math.min(st, time)
            w = (z.lay == "FL" or z.lay == "CW" or z.lay == "PW") ? 2 : 1
            array.push(all, Dz.new(lo, hi, z.mid, layCol(z.lay, z.sg, z.rd), layPri(z.lay), (tag != "" ? tag + " " : "") + z.lab, z.rd, z.tip, st, isLine(z.lay), w))
            n += 1
    n

// Draws one merged zone (the members listed in grp). Returns the price its label sits at and whether the label was pushed right.
drawGroup(array<Dz> all, array<int> grp, float lo, float hi, int barMs, array<box> bs, array<line> ls, array<label> lb, float prevY, int prevStag) =>
    m = array.size(grp)
    pri = array.new_float()
    int st = time
    bool allLn = true
    for j in grp
        d = array.get(all, j)
        array.push(pri, d.pri * 1000.0 + array.size(pri))
        st := math.min(st, d.st)
        if not d.ln
            allLn := false
    ord = array.sort_indices(pri, order.ascending)
    top = array.get(all, array.get(grp, array.get(ord, 0)))
    xR = time + extBars * barMs
    array.push(bs, box.new(st, hi, xR, lo, xloc = xloc.bar_time, border_color = color.new(top.col, 55), border_width = m > 1 ? 2 : 1,
         bgcolor = color.new(top.col, fillT), border_style = allLn ? line.style_dashed : line.style_solid))
    if midLine
        for k = 0 to m - 1
            d = array.get(all, array.get(grp, array.get(ord, k)))
            if k == 0 or allLines
                array.push(ls, line.new(st, d.mid, xR, d.mid, xloc = xloc.bar_time, color = color.new(d.col, k == 0 ? 25 : 45),
                     width = k == 0 ? d.w : 1, style = d.ln ? line.style_dashed : line.style_solid))
    float y = m == 1 ? top.mid : (lo + hi) / 2
    int stag = 0
    if labOn
        names = array.new_string()
        tips = array.new_string()
        string rd = ""
        for k = 0 to m - 1
            d = array.get(all, array.get(grp, array.get(ord, k)))
            if not array.includes(names, d.name)
                array.push(names, d.name)
            if rd == "" and readWord(d.rd) != ""
                rd := readWord(d.rd)
            if k < 12
                array.push(tips, d.name + " " + px(d.mid) + (d.tip != "" ? ": " + d.tip : ""))
        if m > 12
            array.push(tips, "+" + str.tostring(m - 12) + " more")
        nn = array.size(names)
        shown = array.new_string()
        for k = 0 to math.min(mergeN, nn) - 1
            array.push(shown, array.get(names, k))
        string tx = ""
        if m == 1
            tx := top.name + (labPx ? "  " + px(top.mid) : "")
        else
            tx := "x" + str.tostring(m) + "  " + array.join(shown, " / ") + (nn > mergeN ? " +" + str.tostring(nn - mergeN) : "") + (labPx ? "  " + px(lo) + "-" + px(hi) : "")
        tx += labRd and rd != "" ? "  " + rd : ""
        if labStag > 0 and not na(prevY) and math.abs(y - prevY) < close * 0.0006
            stag := prevStag == 0 ? 1 : 0
        xL = time + (labOff + stag * labStag) * barMs
        array.push(lb, label.new(xL, y, tx, xloc = xloc.bar_time, style = label.style_label_left, color = color.new(color.black, 100),
             textcolor = dark ? color.new(top.col, 0) : top.col, size = sz, tooltip = array.join(tips, "\n"), textalign = text.align_left))
    [y, stag]

// Sorts every zone by its bottom, merges the ones that overlap and draws them. Returns how many zones were drawn.
drawAll(array<Dz> all, int barMs, array<box> bs, array<line> ls, array<label> lb) =>
    n = array.size(all)
    int drawn = 0
    if n > 0
        los = array.new_float()
        for d in all
            array.push(los, d.lo)
        idx = array.sort_indices(los, order.ascending)
        cap = mergeMax > 0 ? mergeMax : close * 0.0015
        grp = array.new_int()
        float cLo = na
        float cHi = na
        float prevY = na
        int prevStag = 0
        for k = 0 to n
            bool join = false
            float dLo0 = na
            float dHi0 = na
            if k < n
                d = array.get(all, array.get(idx, k))
                dLo0 := d.lo
                dHi0 := d.hi
                join := array.size(grp) > 0 and mergeOn and dLo0 < cHi + mergeGap and (dHi0 <= cHi or math.max(cHi, dHi0) - cLo <= cap)
            if join
                array.push(grp, array.get(idx, k))
                cHi := math.max(cHi, dHi0)
            else
                if array.size(grp) > 0
                    [y, sg] = drawGroup(all, grp, cLo, cHi, barMs, bs, ls, lb, prevY, prevStag)
                    prevY := y
                    prevStag := sg
                    drawn += 1
                if k < n
                    array.clear(grp)
                    array.push(grp, array.get(idx, k))
                    cLo := dLo0
                    cHi := dHi0
    drawn

if barstate.islast
    for b in bxs
        box.delete(b)
    for l in lns
        line.delete(l)
    for l in lbs
        label.delete(l)
    array.clear(bxs)
    array.clear(lns)
    array.clear(lbs)
    barMs = int(timeframe.in_seconds() * 1000)
    z1 = array.new<Zn>()
    z2 = array.new<Zn>()
    z3 = array.new<Zn>()
    z4 = array.new<Zn>()
    [t1, r1, m1, f1, ok1] = readBox(txt1, z1)
    [t2, r2, m2, f2, ok2] = readBox(txt2, z2)
    [t3, r3, m3, f3, ok3] = readBox(txt3, z3)
    [t4, r4, m4, f4, ok4] = readBox(txt4, z4)
    all = array.new<Dz>()
    int n1 = 0
    int n2 = 0
    int n3 = 0
    int n4 = 0
    // with more than one box on this chart, every box after the first puts its ticker in front of its names (for example QQQ CALL WALL)
    if ok1
        n1 := collect(z1, "", all)
    if ok2
        n2 := collect(z2, ok1 ? t2 : "", all)
    if ok3
        n3 := collect(z3, (ok1 or ok2) ? t3 : "", all)
    if ok4
        n4 := collect(z4, (ok1 or ok2 or ok3) ? t4 : "", all)
    if onDay and not na(dHi)
        prevDay = rthMode and not rthNow and dayofmonth(time, "America/New_York") != dDay
        dh = minH > 0 ? minH : close * 0.00025
        pre = prevDay ? "PREV " : ""
        note = prevDay ? " (the previous day: today's session has not started)." : "."
        array.push(all, Dz.new(dHi - dh / 2, dHi + dh / 2, dHi, cDH, 3, pre + "HOD", "", "High of day so far, live from this chart" + note, dSt, true, 2))
        array.push(all, Dz.new(dLo - dh / 2, dLo + dh / 2, dLo, cDL, 3, pre + "LOD", "", "Low of day so far, live from this chart" + note, dSt, true, 2))
    nz = drawAll(all, barMs, bxs, lns, lbs)
    if infoOn
        pos = infoPos == "Top left" ? position.top_left : infoPos == "Bottom right" ? position.bottom_right : infoPos == "Bottom left" ? position.bottom_left : position.top_right
        if not na(info)
            table.delete(info)
        bg = #000000
        amber = #ffb000
        info := table.new(pos, 3, 7, bgcolor = bg, border_color = #2a2a2a, border_width = 1, frame_color = #ffb000, frame_width = 1)
        table.cell(info, 0, 0, "Q DATA PRO", text_color = amber, text_size = size.small, text_halign = text.align_left)
        table.cell(info, 1, 0, syminfo.root != "" ? syminfo.root : syminfo.ticker, text_color = #ffffff, text_size = size.small)
        table.cell(info, 2, 0, "__VERSION__", text_color = #8a8a8a, text_size = size.tiny)
        row = 1
        for i = 1 to 4
            tk = i == 1 ? t1 : i == 2 ? t2 : i == 3 ? t3 : t4
            fd = i == 1 ? f1 : i == 2 ? f2 : i == 3 ? f3 : f4
            ok = i == 1 ? ok1 : i == 2 ? ok2 : i == 3 ? ok3 : ok4
            rt = i == 1 ? r1 : i == 2 ? r2 : i == 3 ? r3 : r4
            md = i == 1 ? m1 : i == 2 ? m2 : i == 3 ? m3 : m4
            nn = i == 1 ? n1 : i == 2 ? n2 : i == 3 ? n3 : n4
            if fd
                table.cell(info, 0, row, tk, text_color = amber, text_size = size.small, text_halign = text.align_left)
                table.cell(info, 1, row, ok ? str.tostring(nn) + " levels" : "off: for " + rt, text_color = ok ? #00d26a : #8a8a8a, text_size = size.small)
                hm = str.length(md) >= 16 ? str.substring(md, 11, 16) + " ET" : md
                table.cell(info, 2, row, hm, text_color = #c8c8c8, text_size = size.small)
                row += 1
        if row == 1
            table.cell(info, 0, 1, "Paste a Q DATA Pro copy", text_color = #c8c8c8, text_size = size.small, text_halign = text.align_left)
            table.merge_cells(info, 0, 1, 2, 1)
            row += 1
        table.cell(info, 0, row, "ZONES", text_color = amber, text_size = size.small, text_halign = text.align_left)
        table.cell(info, 1, row, str.tostring(nz) + (mergeOn ? " merged" : ""), text_color = #ffffff, text_size = size.small)
        table.cell(info, 2, row, "", text_size = size.small)
'''.replace("__VERSION__", VERSION)

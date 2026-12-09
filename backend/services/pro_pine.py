"""Q DATA Pro (1.43.0): the TradingView script. Paste-in, plain ASCII, never changes between copies of the same version.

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
// charm, vanna, activity stacks (5+), stack zones, heaviest volume and the newest volume.
indicator("Q DATA Pro", "QD PRO", overlay = true, max_boxes_count = 500, max_lines_count = 500, max_labels_count = 500)

// ---- 1. Paste boxes -----------------------------------------------------------------------------------------------------
grpP = "1. Paste levels (each box only draws on its own chart)"
txt1 = input.text_area("", "Box 1 - NDX", group = grpP, tooltip = "In Q DATA: TradingView tab > Q DATA Pro > Copy NDX. Draws on NQ / MNQ charts only.")
txt2 = input.text_area("", "Box 2 - QQQ", group = grpP, tooltip = "In Q DATA: Copy QQQ. QQQ levels come converted to NQ points, so they draw on NQ / MNQ charts only.")
txt3 = input.text_area("", "Box 3 - SPX", group = grpP, tooltip = "In Q DATA: Copy SPX. Draws on ES / MES charts only.")
txt4 = input.text_area("", "Box 4 - any other Q DATA Pro copy", group = grpP, tooltip = "A spare box: any Q DATA Pro copy. It draws only on the charts its copy names.")
use1 = input.bool(true, "Draw: Box 1", group = grpP, inline = "use", tooltip = "Switch a whole data source off without deleting its levels.")
use2 = input.bool(true, "Box 2", group = grpP, inline = "use")
use3 = input.bool(true, "Box 3", group = grpP, inline = "use")
use4 = input.bool(true, "Box 4", group = grpP, inline = "use")

// ---- 1b. Merging ----------------------------------------------------------------------------------------------------------
grpM = "1b. Merge overlapping levels (NDX + QQQ and stacks)"
mergeMode = input.string("All overlapping levels", "Merge", options = ["All overlapping levels", "Same kind across NDX / QQQ only", "Off"], group = grpM, tooltip = "All overlapping levels: anything that overlaps or sits within the merge distance becomes one zone (NDX and QQQ on the same price, or a wall + GEX strike + volume strike stacked together). Same kind only: an NDX level merges with the same kind of QQQ level (call wall with call wall...). Off: every level drawn on its own.")
mergeGap  = input.float(0.0, "Merge levels closer than (points, 0 = auto)", minval = 0.0, step = 0.25, group = grpM, tooltip = "Auto: 0.02% of price, about 5 NQ points. 0.25 means only levels that really overlap.")
mergeMax  = input.float(0.0, "Biggest merged zone (points, 0 = auto)", minval = 0.0, step = 0.25, group = grpM, tooltip = "A stack never grows taller than this, so a long chain of levels does not turn into one huge block. Auto: 0.12% of price, about 30 NQ points. Levels that sit inside one bigger zone (a GEX zone, a QQQ strike) still join it.")
labMax    = input.int(4, "Names in a merged label", minval = 1, maxval = 10, group = grpM, tooltip = "The strongest levels are named first; the rest show as +N. Hover the label for every level in the stack.")
markIn    = input.bool(true, "Mark each level inside a merged zone (short dotted line past the last candle)", group = grpM)
srcOn     = input.bool(true, "Show the source in labels ([NDX], [QQQ], [NDX+QQQ])", group = grpM)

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

// ---- 3. Look ------------------------------------------------------------------------------------------------------------
grpS = "3. Look"
theme   = input.string("White chart", "Chart", options = ["White chart", "Dark chart"], group = grpS)
fillT   = input.int(82, "Zone transparency", minval = 0, maxval = 100, group = grpS)
minH    = input.float(0.0, "Smallest zone height (points, 0 = auto)", minval = 0.0, step = 0.25, group = grpS, tooltip = "Levels without their own band (flip, expected move, charm, vanna) get this height. Auto: 0.025% of price (about 6 NQ points).")
gexH    = input.float(0.0, "GEX / wall zone height (points, 0 = from the strikes)", minval = 0.0, step = 0.25, group = grpS, tooltip = "0 keeps each GEX zone the size of the strikes that hold the gamma. Any other value makes every GEX and wall zone this tall.")
midLine = input.bool(true, "Line at the exact level", group = grpS)
labOn   = input.bool(true, "Labels", group = grpS, inline = "lb")
labSz   = input.string("Small", "", options = ["Tiny", "Small", "Normal"], group = grpS, inline = "lb")
labPx   = input.bool(true, "Price in labels", group = grpS, inline = "lb2")
labRd   = input.bool(true, "HOLD / CHOP / BREAK in labels", group = grpS, inline = "lb2")
labOff  = input.int(3, "Labels sit this many bars right of the last candle", minval = 0, maxval = 200, group = grpS)
extBars = input.int(40, "Zones run this many bars past the last candle", minval = 1, maxval = 500, group = grpS)
startAt = input.string("When Q DATA first saw it", "Zones start", options = ["When Q DATA first saw it", "9:30 open of the data day", "Globex open (6 pm ET)"], group = grpS)
cHold   = input.color(#16a34a, "HOLD / CHOP / BREAK", group = grpS, inline = "rd")
cChop   = input.color(#ca8a04, "", group = grpS, inline = "rd")
cBreak  = input.color(#dc2626, "", group = grpS, inline = "rd")

// ---- 4. Info box --------------------------------------------------------------------------------------------------------
grpI = "4. Info box"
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
        => color.gray

isGex(string L) =>
    L == "CW" or L == "PW" or L == "C0" or L == "P0" or L == "GZ" or L == "GS"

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

// ---- merging and drawing ------------------------------------------------------------------------------------------------
// Every level that is switched on, from every box that is on and fits this chart, is gathered in one list and sorted by price.
// Levels that overlap or sit closer than the merge distance become one zone (NDX + QQQ on the same price, or a wall, a GEX
// strike and a volume strike stacked together): the zone covers them all, takes the color of its strongest level, and its label
// says how many levels and which sources are in it.
type Dz
    float  lo
    float  hi
    float  mid
    int    st
    string lay
    string rd
    string lab
    string tip
    string src
    color  col
    int    pri

var array<box>   bxs = array.new<box>()
var array<line>  lns = array.new<line>()
var array<label> lbs = array.new<label>()
var table info = na
plot(na, "Q DATA Pro", display = display.none)

dark = theme == "Dark chart"
sz = labSz == "Tiny" ? size.tiny : labSz == "Normal" ? size.normal : size.small

layPri(string L) =>
    switch L
        "FL" => 10
        "CW" => 9
        "PW" => 9
        "C0" => 8
        "P0" => 8
        "AS" => 7
        "SZ" => 7
        "GZ" => 6
        "GS" => 5
        "EM" => 5
        "CH" => 4
        "VA" => 4
        "VH" => 4
        "VR" => 3
        => 1

// Adds a box's drawable levels to out. Returns how many.
gather(array<Zn> zs, string src, array<Dz> out) =>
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
            array.push(out, Dz.new(lo, hi, z.mid, math.min(st, time), z.lay, z.rd, z.lab, z.tip, src, layCol(z.lay, z.sg, z.rd), layPri(z.lay)))
            n += 1
    n

drawZone(float lo, float hi, float mid, int st, color col, string lay, string tx, string tip, int members, array<box> bs, array<line> ls, array<label> lb, int barMs) =>
    xR = time + extBars * barMs
    xL = time + labOff * barMs
    tr = members > 1 ? math.max(0, fillT - 6 * math.min(members - 1, 4)) : fillT
    array.push(bs, box.new(st, hi, xR, lo, xloc = xloc.bar_time, border_color = color.new(col, members > 1 ? 25 : 55), border_width = members > 2 ? 2 : 1,
         bgcolor = color.new(col, tr), border_style = (members == 1 and (lay == "EM" or lay == "FL")) ? line.style_dashed : line.style_solid))
    if midLine
        array.push(ls, line.new(st, mid, xR, mid, xloc = xloc.bar_time, color = color.new(col, 25),
             width = (members > 1 or lay == "FL" or lay == "CW" or lay == "PW") ? 2 : 1, style = (members == 1 and lay == "EM") ? line.style_dashed : line.style_solid))
    if labOn
        array.push(lb, label.new(xL, mid, tx, xloc = xloc.bar_time, style = label.style_label_left, color = color.new(color.black, 100),
             textcolor = dark ? color.new(col, 0) : col, size = sz, tooltip = tip, textalign = text.align_left))
    members

srcTag(string s) =>
    srcOn ? "[" + s + "] " : ""

// One stack of levels -> one zone. idx: the list positions in this stack.
flush(array<Dz> all, array<int> idx, array<box> bs, array<line> ls, array<label> lb, int barMs) =>
    k = array.size(idx)
    if k > 0
        Dz top = array.get(all, array.get(idx, 0))
        float lo = top.lo
        float hi = top.hi
        int st = top.st
        int nH = 0
        int nC = 0
        int nB = 0
        string srcs = ""
        string names = ""
        string tips = ""
        int shown = 0
        for i in idx
            d = array.get(all, i)
            if d.pri > top.pri
                top := d
            lo := math.min(lo, d.lo)
            hi := math.max(hi, d.hi)
            st := math.min(st, d.st)
            nH += d.rd == "H" ? 1 : 0
            nC += d.rd == "C" ? 1 : 0
            nB += d.rd == "B" ? 1 : 0
            if not str.contains("+" + srcs + "+", "+" + d.src + "+")
                srcs := srcs == "" ? d.src : srcs + "+" + d.src
            tips := tips + (tips == "" ? "" : "\n") + d.src + " " + d.lab + " " + str.tostring(d.mid, "#,###.##") + ": " + d.tip
        // the label lists the strongest levels first
        pr = array.new_float()
        for i in idx
            dd = array.get(all, i)
            array.push(pr, dd.pri * 100000.0 - dd.mid / 1000000.0)
        ord = array.sort_indices(pr, order.descending)
        for j in ord
            d = array.get(all, array.get(idx, j))
            nm = d.lab
            if shown < labMax and not str.contains(" / " + names + " / ", " / " + nm + " / ")
                names := names == "" ? nm : names + " / " + nm
                shown += 1
        extra = k - shown
        mid = top.mid
        if k > 1 and markIn
            xR = time + extBars * barMs
            for i in idx
                d = array.get(all, i)
                if math.abs(d.mid - mid) > 0.01
                    array.push(ls, line.new(time, d.mid, xR, d.mid, xloc = xloc.bar_time, color = color.new(d.col, 20), width = 1, style = line.style_dotted))
        rd = k > 1 ? (nB > nH and nB >= nC ? "B" : nH >= nC and nH > 0 ? "H" : nC > 0 ? "C" : "-") : top.rd
        rw = readWord(rd)
        head = k > 1 ? "x" + str.tostring(k) + " " : ""
        tx = head + srcTag(srcs) + names + (extra > 0 ? " +" + str.tostring(extra) : "") + (labPx ? "  " + str.tostring(mid, "#,###.##") : "") + (labRd and rw != "" ? "  " + rw : "")
        drawZone(lo, hi, mid, st, top.col, top.lay, tx, tips, k, bs, ls, lb, barMs)
    k > 0 ? 1 : 0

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
    if ok1 and use1
        n1 := gather(z1, t1, all)
    if ok2 and use2
        n2 := gather(z2, t2, all)
    if ok3 and use3
        n3 := gather(z3, t3, all)
    if ok4 and use4
        n4 := gather(z4, t4, all)
    // sort by price, then walk up: a level joins the stack below it when it overlaps or is within the merge distance
    gap = mergeGap > 0 ? mergeGap : close * 0.0002
    capH = mergeMax > 0 ? mergeMax : close * 0.0012
    mids = array.new_float()
    for d in all
        array.push(mids, d.lo)
    ord = array.sort_indices(mids, order.ascending)
    cur = array.new_int()
    float cLo = na
    float cHi = na
    float cMaxH = 0.0
    string cLay = ""
    string cSrc = ""
    int zonesOut = 0
    for i in ord
        d = array.get(all, i)
        bool join = false
        if array.size(cur) > 0 and mergeMode != "Off"
            near = d.lo <= cHi + gap
            fits = math.max(cHi, d.hi) - math.min(cLo, d.lo) <= math.max(capH, math.max(cMaxH, d.hi - d.lo))
            kindOK = mergeMode == "All overlapping levels" or (d.lay == cLay and d.src != cSrc)
            join := near and fits and kindOK
        if join
            array.push(cur, i)
            cHi := math.max(cHi, d.hi)
            cLo := math.min(cLo, d.lo)
            cMaxH := math.max(cMaxH, d.hi - d.lo)
        else
            zonesOut += flush(all, cur, bxs, lns, lbs, barMs)
            array.clear(cur)
            array.push(cur, i)
            cLo := d.lo
            cHi := d.hi
            cMaxH := d.hi - d.lo
            cLay := d.lay
            cSrc := d.src
    zonesOut += flush(all, cur, bxs, lns, lbs, barMs)
    if infoOn
        pos = infoPos == "Top left" ? position.top_left : infoPos == "Bottom right" ? position.bottom_right : infoPos == "Bottom left" ? position.bottom_left : position.top_right
        if not na(info)
            table.delete(info)
        amber = #ffb000
        info := table.new(pos, 3, 7, bgcolor = #000000, border_color = #2a2a2a, border_width = 1, frame_color = #ffb000, frame_width = 1)
        table.cell(info, 0, 0, "Q DATA PRO", text_color = amber, text_size = size.small, text_halign = text.align_left)
        table.cell(info, 1, 0, syminfo.root != "" ? syminfo.root : syminfo.ticker, text_color = #ffffff, text_size = size.small)
        table.cell(info, 2, 0, "__VERSION__", text_color = #8a8a8a, text_size = size.tiny)
        row = 1
        for i = 1 to 4
            tk = i == 1 ? t1 : i == 2 ? t2 : i == 3 ? t3 : t4
            fd = i == 1 ? f1 : i == 2 ? f2 : i == 3 ? f3 : f4
            ok = i == 1 ? ok1 : i == 2 ? ok2 : i == 3 ? ok3 : ok4
            onB = i == 1 ? use1 : i == 2 ? use2 : i == 3 ? use3 : use4
            rt = i == 1 ? r1 : i == 2 ? r2 : i == 3 ? r3 : r4
            md = i == 1 ? m1 : i == 2 ? m2 : i == 3 ? m3 : m4
            nn = i == 1 ? n1 : i == 2 ? n2 : i == 3 ? n3 : n4
            if fd
                st = not ok ? "off: for " + rt : not onB ? "switched off" : str.tostring(nn) + " levels"
                table.cell(info, 0, row, tk, text_color = amber, text_size = size.small, text_halign = text.align_left)
                table.cell(info, 1, row, st, text_color = ok and onB ? #00d26a : #8a8a8a, text_size = size.small)
                hm = str.length(md) >= 16 ? str.substring(md, 11, 16) + " ET" : md
                table.cell(info, 2, row, hm, text_color = #c8c8c8, text_size = size.small)
                row += 1
        if row == 1
            table.cell(info, 0, 1, "Paste a Q DATA Pro copy", text_color = #c8c8c8, text_size = size.small, text_halign = text.align_left)
            table.merge_cells(info, 0, 1, 2, 1)
        else
            table.cell(info, 0, row, "ZONES", text_color = amber, text_size = size.small, text_halign = text.align_left)
            table.cell(info, 1, row, str.tostring(zonesOut) + " on chart", text_color = #ffffff, text_size = size.small)
            table.cell(info, 2, row, mergeMode == "Off" ? "no merge" : "merged", text_color = #8a8a8a, text_size = size.small)
'''.replace("__VERSION__", VERSION)

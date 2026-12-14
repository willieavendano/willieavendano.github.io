"""Run from the repository root after updating POE robot guides, inventories or prints."""

from pathlib import Path
import csv
import html
import re
import subprocess
import zipfile

root = Path("principles-of-engineering/robots")


def esc(x):
    return html.escape(str(x))


def md(p):
    s = subprocess.check_output(
        [
            "node",
            "-e",
            "process.stdout.write(require('./assets/vendor/marked/marked.min.js').parse(require('fs').readFileSync(process.argv[1],'utf8')))",
            str(p),
        ],
        text=True,
    )
    s = s.replace("<table>", '<div class="scroll" tabindex="0"><table>').replace(
        "</table>", "</table></div>"
    )
    return re.sub(
        'href="(?!https?:|#)',
        f'href="{p.parent.name}/' if p.parent.name in ("cad", "code") else 'href="',
        s,
    )


def table(headers, rows):
    return (
        '<div class="scroll" tabindex="0"><table><thead><tr>'
        + "".join("<th>" + s + "</th>" for s in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + str(c) + "</td>" for c in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def csvread(p):
    return list(csv.reader(p.open(encoding="utf-8-sig")))


def details(key, title, content, op=""):
    return f'<details id="{key}" {op}><summary>{title}</summary><article>{content}</article></details>'


def money(x):
    return "$" + format(float(x), ".2f") if x else "–"


def link(name, url):
    return f'<a href="{esc(url)}">{esc(name)}</a>' if url else esc(name)


def bom(p, all=False):
    data = csvread(p)
    rows = []
    for row in data[1:-1]:
        name, q, *cost, url, status, check = row
        rows.append(
            [
                link(name, url),
                esc(q),
                *[
                    "Stock?"
                    if status == "Verify stock"
                    and c == "0.00"
                    and "Raspberry Pi 3 with" not in name
                    else money(c)
                    for c in cost
                ],
                status,
                esc(check),
            ]
        )
    return table(
        [
            "Item / source",
            "Combined buy",
            *(["Joey", "Gustavo"] if all else ["Your share"]),
            "Status",
            "Selection and checks",
        ],
        rows,
    )


def package(folder, page, picture):
    files = []
    for sub in ["cad", "code"]:
        for f in sorted((folder / sub).rglob("*")):
            if not f.is_file() or any(
                q.startswith(".") or q in ("__pycache__", "data", "calibration")
                for q in f.relative_to(folder).parts
            ):
                continue
            if f.suffix in [
                ".stl",
                ".step",
                ".py",
                ".md",
                ".json",
                ".txt",
                ".service",
                ".svg",
                ".pdf",
                ".csv",
                ".scad",
                ".png",
            ]:
                files.append(f)
    files += [
        folder / f
        for f in ["wiring.md", "proof.md", "print.csv", "trials.csv", "bom.csv"]
    ]
    with zipfile.ZipFile(
        folder / "kit.zip", "w", compression=zipfile.ZIP_DEFLATED
    ) as z:
        for f in files:
            z.write(f, folder.name + "/" + str(f.relative_to(folder)))
        page = (
            page.replace("../lab.css", "lab.css")
            .replace("../tracker.js", "tracker.js")
            .replace("../sessions.js", "sessions.js")
            .replace("../sessions.ics", "sessions.ics")
            .replace("../../index.html", "#schedule")
            .replace("← Principles of Engineering", "↑ Build log")
            .replace('<link rel="icon" href="../../../favicon.ico">', "")
            .replace('<a href="kit.zip" download>Download build kit ↓</a>', "")
        )
        z.writestr(folder.name + "/index.html", page)
        for asset in ["lab.css", "tracker.js", "sessions.js"]:
            z.write(root / asset, folder.name + "/" + asset)
        z.write(folder / picture, folder.name + "/" + picture)
        z.write(root / "sessions.ics", folder.name + "/sessions.ics")
        z.writestr(
            folder.name + "/START.txt",
            "Extract the entire folder. Open index.html in a browser for the tracker and guides. Begin with cad/README.md and wiring.md. Read code/README.md before powering anything. Record final tests in trials.csv and use proof.md for scoring. All dimensions are in mm. Prototype only. Check every fit, stop and rating with your teacher.\n",
        )


for id in ["joey", "gustavo"]:
    folder = root / id

    J = id == "joey"
    person = id.title()
    title = "BrickSort" if J else "Cleanup rover"
    lead = (
        "Measure one LEGO brick against a stop, pick it up and deliver it to the small, medium or large bin."
        if J
        else "Find a paper ball, catch it with a lifting scoop and deliver it to a marked tray. Stop if the path is blocked."
    )
    spec = (
        "3 brick sizes · 27 of 30 · 10 s per cycle"
        if J
        else "2 driven wheels · 2 servos · 1 paper ball"
    )
    intro = (
        "Use the Pi 3 to learn distance bands from real bricks. A single length identifies standard 2×2, 2×4 and 2×6 bricks when they are seated correctly. Test this first, then try the optional overhead camera lab."
        if J
        else "Use the Pi 3 to learn two colors from camera frames, one for paper and one for the dock. Start with a supervised floor lane. A color model alone cannot tell safe objects from other clutter."
    )
    trial = (
        "Count actual bins and full-cycle time. Keep drops and rejects in the denominator."
        if J
        else "Count deliveries by looking in the tray. Score the five obstacle stops separately."
    )
    first = (
        "python3 -m joey sim"
        if J
        else "python3 -m venv .venv\nsource .venv/bin/activate\npip install -r requirements.txt\npython step1_sim.py\npython step1_sim.py --fault obstacle"
    )
    step = "pickup.step" if J else "gustavo_assembly.step"
    picture = "arm.svg" if J else "rover.svg"
    cost = csvread(folder / "bom.csv")[-1][2]
    vision_link = '<a href="#vision">Computer vision</a>' if J else ""
    vision_section = ""
    if J:
        vision_section = f'''<section id="vision">
<div class="kicker">Optional extension · March–April</div>
<h2>Can a camera sort a rotated brick?</h2>
<p>Try the same three sizes away from the stop. Use an overhead USB camera and OpenCV to find a bright brick on a white mat, measure its center and estimate its orientation. Compare your results with the distance sensor.</p>
<figure><a href="code/vision-demo.png"><img src="code/vision-demo.png" alt="Synthetic camera test with a square 2×2, a tilted 2×4, a tilted 2×6 and two separate objects marked reject"></a>
<figcaption>Output of the practice program on simulated outlines. The two separate shapes on the right trigger a rejection.</figcaption></figure>
<div class="callout"><b>Camera only · keep actuator power off</b><br>Start after your distance-based arm works. These trials measure recognition. Keep the 30 physical sorts and their 10-second limit as your main demonstration.</div>
{details("camera-lab", "Set up, train and test the camera", md(folder / "code/vision.md"), "open")}
<div class="links"><a href="code/vision.py" download>OpenCV script ↓</a><a href="code/requirements-vision.txt" download>Dependencies ↓</a><a href="#schedule">Record evidence ↑</a></div>
</section>'''
    prints = csvread(folder / "print.csv")[1:]
    n = sum(int(a[1]) for a in prints)
    g = sum(float(a[3]) * int(a[1]) for a in prints)
    t = sum(int(a[4]) * int(a[1]) for a in prints)
    parts = table(
        ["STL in print orientation", "Print", "Envelope (mm)", "g each", "min each"],
        [
            [link(Path(f).stem.replace("_", " "), f), q, d, w, m]
            for f, q, d, w, m, _ in prints
        ],
    )
    s = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {person} · POE</title><link rel="stylesheet" href="../lab.css"><link rel="icon" href="../../../favicon.ico"></head>
<body data-student="{id}">
<header><div class="wrap">
<div class="brow"><a href="../../index.html">← Principles of Engineering</a><span>BLOCK 1 / SPRING 2027</span></div>
<div class="hero"><div><div class="eyebrow">{person}’s robotics project · Pi 3</div>
<h1>{title}</h1><p>{lead}</p><p class="eyebrow">{spec}</p>
<div class="links"><a href="kit.zip" download>Download build kit ↓</a><a href="#schedule">Build periods</a>{vision_link}</div></div>
<figure><img src="{picture}" alt="{"Arm with two long links, base rotation and parallel gripper over the cradle" if J else "Side view of the camera, range sensor and keeper above the lifting scoop"}"></figure></div></div></header>
<nav aria-label="Project sections"><div class="wrap"><a href="#schedule">Tracker</a><a href="#parts">Parts</a><a href="#print">CAD &amp; prints</a><a href="#make">Assembly</a><a href="#wire">Wiring</a><a href="#learn">Code &amp; training</a>{vision_link}<a href="#score">Test log</a></div></nav>
<main><section id="schedule">
<div class="kicker">01 / January 5 – April 27</div><h2>Build log</h2>
<div class="focus"><div><h3 id="tally"></h3><progress id="progress" aria-label="Completed periods" max="17" value="0"></progress><p>17 sessions · 15 h 35 min</p></div>
<div><small id="upcoming"></small><p id="brief"></p><button id="jump">Open next session</button></div></div>
<p>We use the first 55 minutes of each selected block, <b>8:13–9:08 a.m. Eastern</b>. Allow five minutes to set up, forty to build and ten to save evidence and put tools away. On January 5, use the sketch and simulator even if parts are still in transit.</p>
<p>Open a date to change its stage or record a result. Entries stay in this browser on this device. Save a backup after class for another device or to share with your teacher. Avoid personal information.</p>
<div class="tools"><label>Show <select id="filter"><option>Open</option><option>All</option><option>To do</option><option>Building</option><option>Blocked</option><option>Done</option></select></label>
<button class="secondary" id="backup">Download backup</button><label class="load">Import backup<input type="file" id="restore" accept=".json"></label><a href="../sessions.ics" download>Block 1 calendar ↓</a>
<span role="status" id="save-status">Local notes only</span></div>
<div id="sessions"></div><noscript>Enable JavaScript for local progress or download the Block 1 calendar for the dates and assignments.</noscript><p id="empty" hidden>No sessions match. Choose All to see the full schedule.</p></section>
<section id="parts"><div class="kicker">02 / Inventory</div><h2>Parts and cost</h2>
<p><strong>{money(cost)} priced so far</strong> against $100 beyond the Pi. December 14, 2026 estimate. The teacher buys shared packs once. Your share includes allocated shipping and provisional hardware. Check every stock line, tax and additional delivery cost before calling it under budget.</p>
<div class="links"><a href="bom.csv" download>Parts list ↓</a></div>
{details("inventory", "Check quantities, parts and sources", bom(folder / "bom.csv"))}</section>
<section id="print"><div class="kicker">03 / Fabrication</div><h2>Print queue</h2>
<p><strong>{n} parts · {g:.1f} g · {t // 60} h {t % 60:02d} min</strong> estimated. Longest single part {max(int(a[4]) for a in prints)} min. Stay below 300 g and 16 hours total, with no part over four hours. Count failed prints too.</p>
<p><b>Reserve printer time between classes.</b> On January 7 check {'the horn and servo case against the deck. Print 01 first. After the fit check, run 02–04 by January 20, then 05–08 with a second jaw by January 26.' if J else 'the TT motors and both batteries against the deck templates. Run the chassis first. After the fit check, print the deck, four pillars, skid and sensor mast by January 20. Print the scoop, mount, flap and links by January 26.'} Bring a labeled bag of hardware and each finished print to the next build period.</p>
<p>Bambu Studio · A1 mini · 0.4 mm nozzle · PLA Basic · 0.20 mm Standard · three walls · 15% gyroid · narrow internal solid infill detection off. Minutes round up per separate plate, including startup. Use millimeters and check your own slice before printing. {"No supports in estimate." if J else "Normal automatic supports at 30° are included in the rover estimates. Remove all support from pivots and slots before assembly."}</p>
<div class="links"><a href="cad/{step}" download>STEP assembly ↓</a><a href="print.csv" download>Slice record ↓</a></div>
{parts}<p>The kit includes editable CAD source. The assembly shows a reference pose. Model checks cannot establish physical fit, holding strength or sensor visibility.</p></section>
<section id="make"><div class="kicker">04 / Mechanical build</div><h2>From parts to motion</h2>
<figure style="max-width:780px;margin:20px auto"><a href="cad/view.svg"><img src="cad/view.svg" alt="{title} assembly from the STEP model in the {"pickup" if J else "carry"} position"></a><figcaption>Open the drawing to enlarge it. The hardware outlines are simplified. Check clearances with the parts you receive.</figcaption></figure>
<div class="callout"><b>Before the first powered test</b><br>Work with your teacher. Support the mechanism, clear the sweep and test physical power removal. Keep hands and loose leads outside moving parts. Use factory-enclosed power supplies and dry, lightweight payloads only.</div>
{details("assembly", "Read the assembly guide", md(folder / "cad/README.md"), "open")}</section>
<section id="wire"><div class="kicker">05 / Electronics</div><h2>Power and signals</h2>{details("pins", "Pin map and first-power checks", md(folder / "wiring.md"), "open")}</section>
<section id="learn"><div class="kicker">06 / Python lab</div><h2>Train the robot</h2><p>{intro}</p>
<p>Extract the build kit and open a terminal in <code>{id}/code</code>. Begin with the simulator. Install any dependencies while online.</p><pre><code>{first}</code></pre>
{details("python", "Open the full programming and training lab", md(folder / "code/README.md"))}</section>{vision_section}
<section id="score"><div class="kicker">07 / April demonstration</div><h2>Trial by trial</h2><p>{trial}</p><div class="links"><a href="trials.csv" download>Download trial log ↓</a></div>
{details("protocol", "Test protocol and acceptance criteria", md(folder / "proof.md"), "open")}</section></main>
<footer><div class="wrap"><a href="../../index.html">← Principles of Engineering</a> · <a href="#schedule">Back to build log ↑</a></div></footer>
<script src="../sessions.js"></script><script src="../tracker.js"></script></body></html>'''
    (folder / "index.html").write_text(s)
    package(folder, s, picture)
    print(id, "built", len(s))
allparts = csvread(root / "order.csv")
s = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>POE · Parts desk</title>
<link rel="stylesheet" href="lab.css"><style>input[type=number]{width:88px;padding:8px;font:inherit}input[type=checkbox]{width:20px;height:20px}tr:has(:checked){background:#edf8ee}#total{position:sticky;top:0;padding:14px 16px;background:#122940;color:#fff;z-index:1}#total b{color:#a9ede3}.money{font-family:var(--mono)}.money input{font-size:15px}caption{text-align:left;padding:8px 0}@media(max-width:650px){.money tr,.money td{display:block}.money th{display:none}.money td{border:0}.money tr{border-bottom:2px solid #c3cfcf}.money td:before{content:attr(data-h);display:inline-block;min-width:105px;font-weight:bold}.money td:first-child:before{display:none}}</style></head>
<body><header><div class="wrap"><div class="brow"><a href="../index.html">← POE</a> <span>DEC 14, 2026 / USD</span></div><div style="padding:20px 0 35px"><h1>Parts desk</h1>
<p>One order for <a href="joey/index.html">BrickSort</a> and <a href="gustavo/index.html">Cleanup rover</a>. Check every variant before payment.</p>
<div class="links"><a href="https://www.aliexpress.us/p/shoppingcart/index.html">Open AliExpress cart ↗</a><a href="order.csv" download>Combined BOM ↓</a><a href="sessions.ics" download>Calendar ↓</a></div></div></div></header>
<main>
<section><h2>Before ordering</h2>
<p><b>Ten school cart lines · $77.50 + $5.64 shipping = $83.14 estimated.</b> Includes two cameras, one per student. This estimate excludes unrelated items and cart-wide promotions. The cart belongs to the browser session used to assemble it. A different profile can show an empty cart. Use the direct item links below to rebuild it. No order has been submitted.</p>
<ol><li>Keep the current ship-to destination. Confirm its postal code in checkout. Only US storefront estimates were visible. Check every latest arrival against <b>Monday, January 4</b>. The first lab is January 5. “Fastest” is a best case. The controller board window runs right up to January 4.</li>
<li>Review the two screw sets after AliExpress verification. Compare their pack counts with the build guides. The listed amounts use the displayed pre-promotion references. Add the separately linked enclosed supply, USB bank and rechargeable kit from US suppliers or verify equivalents on hand. Check the actual bank and battery-holder dimensions before printing.</li>
<li>Resolve every stock line. Both projects require a teacher-approved power cutoff and protected harness before motion. Cost these if the school cannot supply them. The $100 ceiling applies to each build individually. Confirm shipping, tax, actual variants and promotional repricing before you pay.</li>
<li>For late items, first try local stock or domestic substitutes below. Compare connectors, voltage and mounting holes before buying. If shipment has no carrier acceptance by December 21 or slips past January 4, prioritize Pi boot, sensing and servo electronics locally. Keep the first three sessions on sketches, dry fits and simulation.</li></ol>
<p>US alternatives include <a href="https://www.adafruit.com/product/815">PCA9685</a>, <a href="https://www.adafruit.com/product/3317">VL53L0X</a>, <a href="https://www.adafruit.com/product/3297">DRV8833</a>, <a href="https://www.adafruit.com/product/3777">TT motors</a>, <a href="https://www.adafruit.com/product/3763">65 mm wheels</a> and <a href="https://www.adafruit.com/product/5733">USB camera</a>. Reprice all substitutions and confirm stock before ordering.</p>
</section>
<section><h2>Prepare the lab</h2>
<ol><li><b>January 5–12</b> · Put the unpacked kits on two laptops. Check each Pi boots with actuator power disconnected. Use the physical parts to check hole spacing and battery fit before releasing print jobs. Book about 16 printer-hours in total plus time for changeovers and reprints.</li>
<li><b>January 20–26</b> · Have one tray of labeled parts per student. Inspect links and fasteners, check free motion with horns detached, and check the full sweep with a cardboard load. Keep hardware power disconnected until the wiring review.</li>
<li><b>Before February 4</b> · Verify each protected harness, switch rating, polarity, ground and cutoff using a meter. Center servos one at a time with the mechanism detached. Require one adult spotter at the active mechanism. Stagger the powered tests while the other student works in simulation.</li>
<li><b>Before March integration</b> · Inspect the arm clamp, measure sag, and try a bad brick reading. Check the rover stops after loss of camera, range or kill contact on a stand. Log voltage under load, temperature and any resets. Keep the rover in a bounded floor area. Repeat after any change to power or mechanics.</li>
<li><b>April 22 and 27</b> · Use fresh trial logs for the demonstration and cold-start retest. Collect the log, tracker backup, code settings and evidence of one fix from each student.</li></ol></section>
<section><h2>Check the budget</h2>
<p>Each amount is that student’s share of the complete line. Split shared packs once. Replace amounts with actual costs, including zero for confirmed classroom stock. Check a line when its price, quantity and arrival or availability are confirmed. Values stay in this browser. Do not enter account details.</p></section>
<div id="total" role="status"></div>
<table class="money"><caption>Check the product link for the exact choice.</caption>
<thead><tr><th>Item · quantity</th><th>Joey</th><th>Gustavo</th><th>Verified</th></tr></thead><tbody>"""
for i, (name, q, j, g, url, state, note) in enumerate(
    allparts[1:-1]
    + [
        [
            "Other shipping, tax or missing items",
            "Actual total",
            "0.00",
            "0.00",
            "",
            "Budget",
            "Include extra hardware and any additional delivery costs.",
        ]
    ]
):
    s += f"<tr><td><b>{link(name, url)}</b> · {esc(q)}<br><small>{state}</small> · {esc(note)}</td>"
    for key, price in [("Joey", j), ("Gustavo", g)]:
        control = (
            f'<input type="number" min="0" max="10000" step=".01" data-who="{key}" aria-label="{esc(key + " " + name)}" value="{price}">'
            if price
            else "–"
        )
        s += f'<td data-h="{key}">{control}</td>'
    s += f'<td data-h="Verified"><input type="checkbox" aria-label="Verified {esc(name)}"></td></tr>'
s += """</tbody></table><p id="message"></p></main>
<script>
const fields = [...document.querySelectorAll('input')], storageKey = 'poe-order-2027-2';
try {
  let saved = JSON.parse(localStorage.getItem(storageKey));
  if (!saved) {
    // The previous list had only Gustavo's camera. Preserve edited costs and
    // require a fresh check for the new combined quantity.
    const old = JSON.parse(localStorage.getItem('poe-order-2027-1'));
    const camera = fields.findIndex(el=>el.getAttribute('aria-label').startsWith('Joey GC0307'));
    if (Array.isArray(old) && old.length === fields.length-1 && camera >= 0) {
      old.splice(camera, 0, fields[camera].value);
      old[camera+2] = false;
      saved = old;
    }
  }
  if (saved?.length === fields.length) fields.forEach((el,i)=>{if(el.type==='checkbox')el.checked=saved[i]===true;else el.value=saved[i]});
} catch {}
function update(){
 const nums=fields.filter(e=>e.type==='number');
 const blocked=nums.some(e=>e.value===''||!e.checkValidity());
 const verified=fields.filter(e=>e.type==='checkbox'&&!e.checked).length;
 const totals=['Joey','Gustavo'].map(w=>{
  const sum=nums.filter(e=>e.dataset.who===w).reduce((n,e)=>n+Math.round(100*Number(e.value)),0);
  return w+' $'+(sum/100).toFixed(2)+' · $'+(Math.abs(10000-sum)/100).toFixed(2)+(sum>10000?' OVER':' left');
 });
 document.querySelector('#total').textContent=blocked?'Enter valid nonnegative amounts.':totals.join('   /   ')+'   /   '+verified+' unchecked';
 try{localStorage.setItem(storageKey,JSON.stringify(fields.map(e=>e.type==='checkbox'?e.checked:e.value)))}catch{document.querySelector('#message').textContent='Storage unavailable. Record changes in your downloaded BOM.'}
}
document.addEventListener('input',update);update();
</script></body></html>"""
(root / "order.html").write_text(s)

# Home Server Hardware Selection

## Guiding Philosophy

For a 24/7 home server, **used enterprise-grade office mini PCs** (HP EliteDesk, Dell OptiPlex, Lenovo ThinkCentre) offer the best value. They're built for always-on operation, sip power (~15-30W idle), and cost ~500rb-1jt on Tokopedia/Shopee.

**Skip:** Consumer desktops (noisy, power-hungry), generic "builtup" PCs (mixed-quality parts, questionable PSU), Raspberry Pi (too slow for MySQL/Docker).

---

## CPU Generations — What Matters

| Gen | Example CPU | Year | Cores | PassMark | Verdict |
|-----|------------|------|-------|----------|---------|
| 2nd | i5-2400 | 2011 | 4 | ~4,600 | ❌ Too old (15yr). Skip. |
| 4th | **i5-4570** | 2014 | 4 | ~5,800 | ✅ Sweet spot for budget 1jt |
| 6th | **i5-6500** | 2015 | 4 | ~6,300 | ✅ Better perf, DDR4, ~35-65W |
| 8th+ | i5-8500 | 2018 | 6 | ~10,000 | ⚡ Faster but >1.5jt |

**Rule:** For budget ≤1jt, aim for **4th gen (Haswell) or newer**. Older than 4th gen is not worth any price.

---

## Form Factors

| Size | Example | Volume | Max Storage | PCIe Slots | Power | Verdict |
|------|---------|--------|-------------|------------|-------|---------|
| **Mini** (1L) | EliteDesk 800 G1 Mini | ~1L | 1x 2.5" | None | ~15W | 🏆 Best for pure server |
| **SFF** (Small) | ProDesk 600 G1 SFF | ~5L | 2.5"+3.5"+DVD | 3-4 slots | ~30-65W | Good if you need expansion |
| **Tower** | EliteDesk 800 Tower | ~15L | Multiple | 4+ slots | ~80-100W | ❌ Too big, power-hungry |

**For a headless server (SSH only):** Mini form factor is ideal — toss in a corner, silent, low power.

**For tinkering (GPU, extra disks):** SFF gives expansion without full tower size.

---

## RAM — What to Look For

| CPU Gen | RAM Type | Slots | 8GB Harga Bekas | Notes |
|---------|----------|-------|-----------------|-------|
| 4th gen (G1) | **DDR3 DIMM** (desktop) | 2-4 | ~50-100rb | Cheap, plentiful |
| 6th gen (G2) | **DDR4 DIMM** (desktop) or **SODIMM** (laptop, in Mini) | 2-4 | ~100-150rb | DIMM cheaper than SODIMM |
| 6th gen Mini | **DDR4 SODIMM** | 2 | ~150rb | Laptop RAM — pricier |

**Minimum for server:** 8GB. **Recommended:** 8GB for MySQL + Docker. **Future-proof:** 16GB if you find a deal.

**Key check:** Mini PCs often use **SODIMM (laptop RAM)** while SFF/Tower use **DIMM (desktop RAM)**. Verify before buying.

---

## Storage — SSD vs HDD

| Type | Speed | Harga Bekas | Harga Baru | For Server |
|------|-------|-------------|------------|------------|
| SSD 120GB SATA | ~500 MB/s | ~100-150rb | ~150rb | 🏆 OS + MySQL + Docker |
| SSD 240GB SATA | ~500 MB/s | ~150-200rb | ~250rb | Better value per GB |
| SSD 256GB NVMe | ~2000 MB/s | ~200-300rb | ~350rb | Overkill for most home servers |
| HDD 500GB | ~80 MB/s | ~50rb | — | ❌ Too slow for OS/DB |

**Critical:** A server **must** have an SSD for the OS drive. MySQL on HDD is painful. HDD can be secondary storage.

### Dual Drive Setup (SSD + HDD)

Best of both worlds: keep both drives.

```
SSD (~120-256GB) → Install Ubuntu + MySQL + Docker    → Fast ⚡
HDD (~500GB)     → Mount as /storage or /backup        → Cheap storage 🐌
```

**How:** Most SFF/mini PCs have 2+ SATA ports. Just plug the SSD into the empty slot — no need to remove the HDD. Ubuntu installer detects both; install OS on SSD, mount HDD later.

**Bargaining tip:** If a listing has HDD but you want SSD, ask the seller:
> *"Bang, kalau HDD-nya gak usah, harganya jadi berapa?"*

They often knock off 50-100rb if they keep the HDD. Use that savings for a new SSD.

---

## What Searches to Run on Tokopedia

```
# Complete (ready to use) — plug and play:
"elitedesk 800 g1 i5" bekas ram 8gb ssd
"prodesk 600 g1 i5" siap pakai
"optiplex 3020 i5" fullset
"thinkcentre m73 i5" ssd

# Barebones (need to add parts — cheaper but more work):
"elitedesk 800 g2" kosongan
"prodesk 400 g3" tanpa ram hdd
```

---

## Seller Evaluation Checklist

Before buying, ask the seller:

```
1. "Sudah include RAM sama SSD/HDD?"   — Complete or barebones?
2. "Ada charger/adapter/power brick?"   — Mini PCs need external PSU
3. "CPUnya apa? Ada foto BIOS?"         — Verify actual CPU model
4. "Ada garansi?"                       — Minimum 7 hari
5. "Mereknya HP/Dell/Lenovo atau random?" — Brand matters for reliability
6. "Include kabel power + VGA/HDMI?"    — Need these for initial setup
7. "Ukuran casing (mini/SFF/tower)?"    — Verify form factor
```

---

## HP ProDesk vs EliteDesk

Both are HP business desktops. Main differences:

| Feature | EliteDesk | ProDesk |
|---------|-----------|---------|
| Target | Enterprise / corporate | Small business / education |
| Build quality | Premium — solid caps, better cooling | Good — slightly cheaper components |
| PSU | Branded (Delta, Lite-On), reliable | Branded but lower wattage |
| vPro (remote mgmt) | ✅ Yes | ❌ No |
| Price | 10-20% more | Cheaper |
| Same gen CPU | Same i5/i7 options | Same i5/i7 options |

**For a home server:** ProDesk is fine. Same CPU performance, save 100-200rb. Only need EliteDesk if you get it for the same price.

---

## Red Flags — Skip These

| Item | Why |
|------|-----|
| Generic "builtup" without brand name | Random parts, questionable PSU (fire risk), no 24/7 reliability. Typically has **zero case fans** — just the CPU cooler, leading to heat buildup in Indonesian climate. |
| **Lenovo ThinkCentre 710Q** (most listings) | Usually ships with **Celeron or Pentium** (N-series/J-series Atom-based), NOT Core i3/i5/i7. These are too weak for MySQL + Docker. Always verify the exact CPU model — if it says "Celeron J4125" or "Pentium N5000", skip it. |
| Any PC with **no RAM listed** | You'll pay extra for DDR4 SODIMM (expensive) |
| "i7" but older than 4th gen | i7-2600 (2011) is slower than i5-4570 (2014) |
| Tower case described as "mini" | Dishonest seller; verify dimensions |
| "Fullset" with CRT/monitor you don't need | You're paying for junk you'll throw away |
| No video of unit booting | Used PCs should show BIOS screen at minimum |
| **Full-size tower** (HP Compaq 8200, Dell OptiPlex 390/790) | 15+ years old, capacitors degrading, PSU drying out, ~100W+ idle power. Only worth it if **under 300rb** and you're on a shoestring budget. |

---

## Budget Tiers (Harga Tokopedia, mid-2026)

**⚠️ Prices change weekly.** These are approximate ranges from mid-2026. Search current listings to verify — the right price depends on what sellers post this week, not what last month's guide says.

| Budget | What you can expect |
|--------|--------------------|
| **~500-700rb** | i5-4th gen, 4GB, HDD — perlu upgrade RAM + SSD |
| **~700-900rb** | i5-4th gen, 8GB, SSD — sweet spot, siap pakai |
| **~800-1jt** | i5-6th gen, 8GB, SSD — newer, DDR4, more efficient |
| **1-1.5jt** | i5-8th gen, 8GB, SSD — 6 cores, NVMe capable |
| **1.6jt+ Fullset** | Same specs but includes monitor + keyboard + mouse (usually not worth buying if you only need the PC) |

---

## Docker Container RAM Estimates (for capacity planning)

When running a typical LAMP/LEMP stack in Docker:

| Container | RAM Usage | Notes |
|-----------|-----------|-------|
| PHP/Apache web app | ~50 MB | Lightweight |
| MySQL 8.0 | **~370 MB** | The heavy one — databases always want RAM |
| Docker daemon (always running) | ~60 MB | Even with no containers |
| **Total Docker stack** | **~480 MB** | |

**Takeaway:** A server needs at least **2GB** available RAM just for Docker + MySQL comfortably. With 8GB total RAM, you have plenty of headroom for Hermes, ARAHIN, or other services alongside Docker.

---

## Accessing the Server Remotely

**On your home network (LAN):**
```bash
# Find the server's IP from your router admin page (192.168.1.1)
# Then from your laptop:
ssh user@192.168.1.xxx
```

**From anywhere (internet):**
- **Tailscale** (recommended): Install on server + laptop → `tailscale up` → `ssh user@hostname` from anywhere
  ```bash
  curl -fsSL https://tailscale.com/install.sh | sh
  tailscale up       # login with Google/GitHub
  tailscale funnel 80  # optional: expose a port publicly
  ```
- **Cloudflare Tunnel**: Better for production/public apps
- **Dynamic DNS + Port Forwarding**: Free but more complex (requires router config)

**Monitor not needed after initial setup** — just borrow a TV once, install Ubuntu + enable SSH, then run headless forever.

# Reference scan tool for the four supported cars

**Question.** Which affordable commercial scan tool can make a full-system reference scan (every control unit, not only the engine) of all four supported cars: Hyundai Elantra 2015 (GCC), Hyundai Elantra 2025 (China market), Ford Fusion 2012 (GCC) and Ford Expedition 2009 (GCC)? It must be buyable in Saudi Arabia and delivered before about 20 December 2026, because the Fusion and the 2025 Elantra are only available until 31 December 2026.

Ticket: Which reference scan tool covers all four cars (#7)

Research only: nothing here is built yet.

All sources were checked on 2026-12-06. Where the page came back as a cached copy, the Sources list says so and gives the copy's date if one was shown.

## Short answer

- **Recommended:** the **Autel MaxiCheck MX900**, a wired all-systems tablet, bought from CompuCar. CompuCar says it is Autel's authorised distributor in Saudi Arabia. It lists the MX900 at **SAR 2,200 before VAT**, which comes to about **SAR 2,530 with 15 % VAT (about USD 675)**. You can collect it from CompuCar's centre in Jeddah. Autel's manual says the MX900 saves scan reports as PDF, prints them and sends them to Autel's cloud. Its Auto Scan screen marks every system as having faults, passed, or "Not Scanned". [CompuCar][compucar-home], [CompuCar MX900][compucar-mx900], [MX900 manual][mx900-manual]
- **Add for both Fords (about SAR 180):** **FORScan** with a vLinker FS USB or OBDLink MX+ adapter. FORScan is an independent diagnostic program for Ford-group cars, not made by Ford. Its maker says it reads trouble codes from all modules on Ford, Lincoln and Mercury from 1996 to 2022, works out how the car's networks are laid out, and reaches the medium-speed CAN bus (MS-CAN) through the recommended adapters. This gives a second, independent reference for the two Fords. [FORScan][forscan-home], [FORScan Lite, Saudi App Store][forscan-lite-sa], [vLinker FS USB][vlinker-fs]
- **Fallback:** the **Launch X-431 PRO3 SE**, from the same dealer, at SAR 4,519.75 before VAT (about SAR 5,198 or USD 1,386 with VAT). Buy it only if the MX900 can't reach the China-market Elantra's control units. The dealer should first show that the Launch can, because its China-market coverage is not confirmed either. [CompuCar][compucar-home], [CompuCar PRO3 SE][compucar-pro3se]
- **Update, 2026-12-06: Autel's coverage checker lists all four cars for the MX900**, including the China-market Elantra. It was queried in a browser after this note was first written. See "Autel coverage checker results" below. What it can't say is whether a unit sold in Saudi Arabia ships with the Beijing Hyundai software package; ask the seller.
- *(Superseded by the update above.)* Full-system coverage of the China-market Elantra 2025 could not be confirmed from documents, because every maker's online coverage checker is a JavaScript application that the research tools could not query.

## The four cars, as far as they matter here

- **Elantra 2025, China market.** Beijing Hyundai sells it as 全新伊兰特 ("all-new Elantra"). Its model page lists a 1.5 L naturally aspirated multi-point-injection engine and a chain-belt CVT. It also lists a China-specific connected system (智能网联系统4.0), co-developed with a Chinese telecom company, with Baidu-based navigation and CarLife. [Beijing Hyundai][bh-home], [Beijing Hyundai Elantra][bh-elantra] The infotainment and telematics units are the ones most likely to be missing from, or unnamed in, a scan tool that isn't sold in China. That is an inference, not a checked fact.
- **Elantra 2015, Fusion 2012, Expedition 2009 (GCC).** Each falls inside the year ranges the makers state for their Hyundai and Ford coverage (see the table). None was confirmed model by model in a coverage checker, for the reason given above.

## Autel coverage checker results

Queried in a browser on 2026-12-06 at [Autel's coverage checker][autel-coverage]: product "MaxiCheck MX900", diagnostic tools, function "Read codes".

| Car | Make and model as Autel lists them | Systems with "Read codes" | Software needed |
|---|---|---|---|
| Elantra 2025, China market | Beijing Hyundai → 7th-generation Elantra (CN7C), 2025 (years 2020–2025 listed) | About 25: engine, CVT, ABS/ESC, airbag, power steering, cluster, integrated body unit (BCM, smart key, immobiliser, tyre pressure), A/C, front camera, front radar, rear corner radars, rear-view monitor, audio-video-navigation, central gateway (ICU), front and rear seat heater/ventilation, mood lamp, wireless charger, low-voltage DC/DC | Beijing Hyundai V2.19 or later |
| Elantra 2015, GCC | Hyundai (USA) → Elantra (MD), 2015. The "Hyundai (General)" region doesn't list the MD. | 15: engine, automatic transaxle, ESC, airbag, occupant detection, power steering, BCM, smart junction block, smart key, cluster, cluster variant coding, tyre pressure, A/C, headlamp levelling, telematics | Hyundai V2.19 or later |
| Fusion 2012, GCC | Ford → Fusion, 2012 | About 27 modules, including PCM, TCM, ABS, RCM, OCS, PSCM, IPC, GEM/SJB, HVAC, ACM, APIM, FCIM, FDIM, GPSM, DSP, PAM, blind-spot (SODL/SODR), 4X4M | Ford V2.20 or later |
| Expedition 2009, GCC | Ford → Expedition, 2009 | About 24 modules, including PCM, TCM, ABS, RCM, IC, GEM/SJB, HVAC, ACM, APIM, RETM, SDARS, DSM, DCSM, DSP, LTM, PAM, running boards (PRB), VDM, 4X4M | Ford V2.20 or later |

The Ford lists cover every option the model year could have, so not every module will be fitted to the GCC cars. The checker lists coverage per software version, not per sales region. Whether a Middle East unit includes the **Beijing Hyundai** package (and runs the MD Elantra under the USA package) is the question for the seller.

## What could not be checked, and how to finish it

*(Item 1 below was written before the checker was queried in a browser; see the results above.)*

1. **Coverage checkers.**
   - Autel's checker shows only empty table templates and a maintenance notice. [Autel coverage][autel-coverage]
   - Launch's "Vehicle Coverage" link redirects to a plain-HTTP JavaScript application. [Launch home][launch-home]
   - Launch's product pages say they need JavaScript. [Launch PRO3 SE product page][launch-pro3se-page]
   - Topdon's checker showed "No Data". [Topdon coverage][topdon-coverage]
   - Foxwell's brand list never loaded. [Foxwell coverage][foxwell-coverage]
   - Thinkcar's site rendered only "Loading…". [Thinkcar][thinkcar]

   **To do by hand:** open [Autel's checker][autel-coverage], choose product "MaxiCheck MX900" and function "System Scan", then look up each car by region, make, model and year. Note whether a China region or a "Beijing Hyundai" make appears. Do the same in Launch's checker for the X-431 PRO3 SE. Better still, ask CompuCar to show the tool connecting to the China-market Elantra before paying. Keep the VIN in chat with the seller. It never goes in this repository.
2. **Amazon.sa and noon.** Their search and product pages refused automated reading (robots.txt), so **no Amazon.sa or noon price or delivery date is confirmed here**. The only noon product page that could be read was a cached copy showing a July delivery date, so it was useless for timing. Check these two sites in a browser before buying.

## Candidates compared

"Range" means the maker's general coverage statement includes the car. "Unconfirmed" means no primary source names the car or its market.

| Tool | Elantra 2015 GCC | Elantra 2025 China | Fusion 2012, Expedition 2009 | Saves or exports a report | Shows which units answered / bus | Subscription and region | Price, where in Saudi Arabia |
|---|---|---|---|---|---|---|---|
| **Autel MaxiCheck MX900** (wired) | Range (Hyundai software: ten regions, 2008–2021 [Autel CN list 2020][autel-cn-2020]) | **Unconfirmed** | Range ("1996 and newer" U.S., Asian and European vehicles [Autel MX900][autel-mx900]) | Yes: PDF, print, Autel cloud, QR/email/SMS sharing [manual][mx900-manual] | Units: yes (faults with count / pass / "Not Scanned"). Bus: **no** [manual][mx900-manual] | 1 year of free updates, then paid renewals (US terms) [Autel US][autel-us-mx900]. Tools carry a sales region [Autel NA][autel-na-region] | SAR 2,200 + VAT ≈ SAR 2,530 ≈ USD 675, CompuCar (Jeddah, pickup) [CompuCar][compucar-home] |
| **Launch X-431 PRO3 SE** | Range (dealer's brand list) [CompuCar PRO3 SE][compucar-pro3se] | **Unconfirmed**. The dealer's list includes several China joint-venture packages but no Beijing Hyundai [CompuCar PRO3 SE][compucar-pro3se] | Range (dealer's brand list) [CompuCar PRO3 SE][compucar-pro3se] | Yes: health report saved, printable, "Save as PDF", copy to PC over USB [PRO3 V+ 5.0 manual][launch-manual] | Units: yes (red with DTC count, green; topology view). Bus: not stated [manual][launch-manual] | Per-package update period; "Renew" through Launch's shop when it expires; serial number plus activation code [manual][launch-manual] | SAR 4,519.75 + VAT ≈ SAR 5,198 ≈ USD 1,386, CompuCar [CompuCar][compucar-home] |
| **FORScan** + vLinker FS / OBDLink MX+ | No (Ford and Mazda only) | No | Range (Ford 1996–2022 MY) [FORScan][forscan-home] | Not checked from a primary page | Units: all modules' DTCs. Network layout detected; per-module bus label not confirmed [FORScan][forscan-home] | FORScan Lite: SAR 29.99 one-off on iOS, no in-app purchases listed [App Store SA][forscan-lite-sa]. Extended licence only for configuration and programming [FORScan][forscan-home] | Adapter USD 39.99 ≈ SAR 150 (vLinker FS USB) [Vgate][vlinker-fs], or USD 139.95 ≈ SAR 525 (MX+) [OBDLink][obdlink-mxp]. Saudi stock not confirmed |
| Autel MaxiAP AP200 (Bluetooth dongle + app) | Range for "all systems" on 2006+ [Autel US AP200][autel-ap200] | Unconfirmed | Range (2006+) | PDF repair reports [App Store SA][ap200-sa] | Not stated | One make free. Extra makes SAR 99.99 a year each, including Ford and Hyundai [App Store SA][ap200-sa] | Discontinued in the US [Autel US AP200][autel-ap200]. Saudi stock not confirmed |
| Topdon ArtiDiag Pro / ArtiDiag800 BT 2 | Range ("100+" / "80+" makes) [ArtiDiag Pro][topdon-adpro], [ArtiDiag800 BT 2][topdon-ad800] | Unconfirmed | Range | Reports saved and shared [ArtiDiag Pro][topdon-adpro] | Not stated | "2-Year" free-update badge, terms not given [ArtiDiag800 BT 2][topdon-ad800] | No price on the maker's pages. Maker's shops are US, EU and AU only. No Saudi seller found |
| OBDeleven | **No**: Hyundai gets basic OBD-II only [OBDeleven][obdeleven-support] | No | Ford: US-market models only [OBDeleven][obdeleven-support] | — | — | — | Ruled out |
| OBDLink app (enhanced diagnostics) | Hyundai/Kia add-on exists (MX+ only) [OBDLink][obdlink-addons] | No | Ford add-on exists [OBDLink][obdlink-addons] | Saves a diagnostic report; CSV logs [OBDLink app][obdlink-app] | Not stated | OEM add-ons are mainly for North American vehicles [OBDLink][obdlink-addons] | Not a reference for GCC or China-market cars. Keep the MX+ only as a FORScan adapter |
| Thinkcar (ThinkScan, ThinkDiag) | Not checked | Not checked | Not checked | Not checked | Not checked | Not checked | Maker's site wouldn't render [Thinkcar][thinkcar]. No Saudi seller found |

Notes on the table:

- **Autel MX900, "which units answered".** Auto Scan lists every system with "Fault(s) | #", "Pass | No Fault", or "Not Scanned". The manual uses "Not Scanned" both for a system that wasn't scanned and for one the tablet couldn't reach. The ECU Information screen shows unit type and version numbers. The manual doesn't mention protocol or CAN ID. [MX900 manual][mx900-manual] The manual lists the protocols the tablet supports in general (ISO 15765, K/L-line, CAN FD among them), not which one each system used. [MX900 manual][mx900-manual] So the MX900 tells Motorphile *which* control units answered, but not *on which bus*. For the Fords, FORScan adds the network layout. For the Hyundais, the bus has to be found by Motorphile's own work.
- **Autel MX900 on autel.com** (international page): it calls the tablet an all-electronic-systems tool for "U.S., Asian, and European vehicles, 1996 and newer", with wired communication over USB-C, Android 11, and pre- and post-scan reporting. [Autel MX900][autel-mx900]
- **Launch PRO3.** The only manual found is for the PRO3 (V+ 5.0), filed with the FCC in 2023. It is not the PRO3 SE manual. The SE's own manual wasn't found, so its report features are assumed similar, not confirmed. [PRO3 V+ 5.0 manual][launch-manual]
- **US imports.** desertcart.com.sa lists an MK808S at SAR 4,655 (about USD 1,241) and an OBDLink MX+ at SAR 1,034 (about USD 276). Neither listing gives a delivery date. [desertcart MK808S][desertcart-mk808s], [desertcart MX+][desertcart-mxp] For Autel, that is well above the authorised local price, and it carries the region risk described below.

## The China-market Elantra

What the makers' own documents show:

- **Autel, in its China-market software lists, has a separate package for Beijing Hyundai.** It is named 北京现代 and sits apart from 现代 (Hyundai). One update adds Beijing Hyundai's 2023 悦动 (ID) and 悦纳 (YC). [Autel CN update list][autel-cn-2404] Another adds the 沐风 (NU2). [Autel CN update list][autel-cn-2312] Neither mentions the Elantra (伊兰特). These lists come from Autel's Chinese site, so they describe Autel's tools sold in China. They don't say whether the Beijing Hyundai package ships on a tool sold in the Middle East.
- **Autel, Dec 2020:** a Chinese-language release list says Autel's Hyundai diagnostic software (V3.00) covers Hyundai and Kia across "ten regions" for 2008–2021. Its examples include Sonata (DN8C) and K5 (DL3C). [Autel CN list 2020][autel-cn-2020] The "C" suffix suggests China-market versions; that is my reading, and the document doesn't say so. It also doesn't name the ten regions or the product lines the row applies to.
- **Launch:** the Saudi dealer's brand list for the PRO3 SE has China joint-venture packages such as "Chinese Ford", "Chinese Mazda", Dongfeng Honda and Dongfeng Nissan. It has no Beijing Hyundai. [CompuCar PRO3 SE][compucar-pro3se] This is the dealer's text, not Launch's. No Launch source was found that says either way.

So the question can't be closed from documents. It needs a test on the car itself, or the coverage-checker lookup above. If the MX900 reaches only some of the Elantra's units, record exactly which ones, and treat the rest as unknown for Motorphile's comparison.

## Region locks and accounts

- **Autel tools have a sales region.** Autel's information-query page shows a "Device Region" and a "Usage Region" for each serial number. [Autel information query][autel-query] Autel North America says its tools are built for the US and Canada and that a tool's region can be seen under Settings → About → Region. It also says tools from outside the authorised channel can face update and "out-of-market registration" problems. [Autel NA][autel-na-region] So buy a unit sold for this region from a local authorised seller, not a US import. The claim that an Autel tablet *stops working* outside its region comes from a retailer's blog, not from Autel, and is not confirmed here.
- **Autel accounts and updates:** the MX900 manual says updates come through the tablet's Update app and need internet. [MX900 manual][mx900-manual] The US page says one year of updates is included. Later updates are sold through the tool and the linked Autel account. [Autel US][autel-us-mx900] Autel's international page doesn't state the update term. [Autel MX900][autel-mx900] Creating the Autel account is the owner's step.
- **Launch:** you register with the serial number and activation code from the envelope in the box. Each software package then has an upgrade period you can see on the tablet. [PRO3 V+ 5.0 manual][launch-manual] Launch's distributor page lists no Middle East distributor; CompuCar's claim to be an authorised Launch dealer is its own. [Launch distributors][launch-distributors], [CompuCar][compucar-home]
- **FORScan Lite:** sold in the Saudi App Store. Its listing recommends OBDLink MX+, vLinker FS Bluetooth or vLinker FD BLE adapters. [App Store SA][forscan-lite-sa]

## Buying plan (deadline 31 December 2026)

1. **This week:** phone or message CompuCar to confirm three things: the MX900 is in stock and sold for this region, the total price with VAT, and how fast they ship or whether pickup works. Ask them to run the coverage lookup for all four cars, especially the China-market Elantra, and whether they will let the tool be tried on that car or take it back if it fails. The website says the device can be collected from its centre in Jeddah. It states no shipping time or return policy. [CompuCar][compucar-home], [CompuCar MX900][compucar-mx900]
2. **Order the FORScan adapter at the same time** (vLinker FS USB for FORScan on Windows, or OBDLink MX+ for FORScan Lite on a phone). It costs little and covers the Fords even if the tablet is late.
3. **Scan the Fusion and the 2025 Elantra first.** Of the four cars, only those two have a deadline.
4. **Read-only.** In Auto Scan, the MX900 puts a **Quick Erase** button next to **Report**. Quick Erase erases all fault information after the scan. [MX900 manual][mx900-manual] Never tap it. Clearing codes would destroy the reference and break CLAUDE.md rule 3. The same applies to clear or erase buttons in FORScan and Launch.
5. **Where reports go.** MX900 reports ask for the licence plate and mileage, and records are matched to the VIN. [MX900 manual][mx900-manual] Every exported report is real-car data. It belongs in the git-ignored `captures/private/`, never in this repository (CLAUDE.md rule 2). Turn off automatic cloud upload if you don't want copies on Autel's servers. [MX900 manual][mx900-manual]

## Prices used

- VAT is 15 % on most supplies in Saudi Arabia. [ZATCA][zatca-vat]
- USD figures use the fixed rate of SAR 3.75 to USD 1. [SAMA][sama-peg]
- CompuCar's prices are shown before VAT. [CompuCar][compucar-home]
- The CompuCar page was read through a cached copy of unknown age, so **confirm prices with the seller**.

| Item | SAR | USD | Source |
|---|---|---|---|
| Autel MaxiCheck MX900 | 2,200.00 + VAT = 2,530.00 | ≈ 675 | [CompuCar][compucar-home] |
| Launch X-431 PRO3 SE | 4,519.75 + VAT ≈ 5,197.71 | ≈ 1,386 | [CompuCar][compucar-home] |
| Launch X-431 PRO3 LINK | 6,016.50 + VAT ≈ 6,918.98 | ≈ 1,845 | [CompuCar][compucar-home] |
| FORScan Lite (iOS) | 29.99 | ≈ 8 | [App Store SA][forscan-lite-sa] |
| vLinker FS USB | ≈ 150 before shipping and import costs | 39.99 | [Vgate][vlinker-fs] |
| OBDLink MX+ | ≈ 525 before shipping and import costs | 139.95 | [OBDLink][obdlink-mxp] |
| Autel AP200 extra make, per year | 99.99 | ≈ 27 | [App Store SA][ap200-sa] |

For comparison, Autel's US site metadata shows USD 559 for the MX900, while the page itself says to ask a dealer. [Autel US][autel-us-mx900]

## Open questions

- Does an MX900 sold in Saudi Arabia include the Beijing Hyundai software package (V2.19 or later) that Autel's checker lists for the China-market Elantra? Only the seller, or a test on the car, can answer this.
- Is CompuCar's MX900 a unit sold for the Middle East, and in stock for delivery before 20 December? What is its update term outside the US?
- Do the GCC Fusion 2012 and Expedition 2009 appear in Autel's checker under Ford USA or under another region?
- Does FORScan label each module with its bus (HS-CAN or MS-CAN) in its module list? Its module-list page refused automated reading.

## Sources

All checked 2026-12-06. "Cached" means the fetch service returned a stored copy; the date after it is the copy's own date where one was shown.

- Autel vehicle coverage checker; cached 2026-12-06: <https://www.autel.com/vehicle-coverage/coverage2>
- Autel information query: device and usage region: <https://www.autel.com/service/4253.jhtml>
- Autel North America, authorised tools and region; cached, date unknown: <https://autel.us/authorized-autel-tools/>
- Autel MaxiCheck MX900, international page; cached 2026-12-02: <https://www.autel.com/mk2/4063.jhtml>
- Autel MaxiCheck MX900, US page: <https://autel.us/product/maxicheck-mx900/>
- MaxiCheck MX900 user manual V2.1; cached 2026-12-05: <https://autel.us/wp-content/uploads/MaxiCheck_MX900_User_Manual_EN_V2.1.pdf>
- Autel China, software release list, Dec 2020: <https://www.auteltech.cn/u/cms/wwwcn/202102/04171521fmxa.pdf>
- Autel China, software update list with 北京现代 V7.70; cached 2026-11-20: <https://auteltech.cn/u/cms/wwwcn/202404/30104122gmyd.pdf>
- Autel China, software update list with 北京现代 V13.50: <https://www.auteltech.cn/u/cms/wwwcn/202312/12185524m34m.pdf>
- Autel MaxiAP AP200, US page: <https://autel.us/?p=642>
- MaxiAP-AP200 app, Saudi App Store; cached 2026-11-24: <https://apps.apple.com/sa/app/maxiap-ap200/id1338602548>
- Beijing Hyundai, model list: <https://www.beijing-hyundai.com.cn/>
- Beijing Hyundai, 全新伊兰特 model page: <https://elantra.beijing-hyundai.com.cn/>
- Launch Tech, international home page with the "Vehicle Coverage" link: <https://en.cnlaunch.com/>
- Launch X-431 PRO3 SE product page; needs JavaScript: <https://cicpus.cnlaunch.com/api/thirds/redirect/goodsInfo?goods_no=341192601>
- Launch Tech, where to buy: <https://en.cnlaunch.com/distributor/>
- Launch PRO3 (V+ 5.0) user manual V1.00.000, 2023, as filed with the FCC; cached, date unknown: <https://fcc.report/FCC-ID/XUJX431PROV5/6792819.pdf>
- CompuCar, Jeddah: prices, VAT note, pickup; cached, date unknown: <https://compu-car.com/en/>
- CompuCar, Autel MaxiCheck MX900 page; cached, date unknown: <https://compu-car.com/en/?p=17391>
- CompuCar, Launch X-431 PRO3 SE page with brand list; cached, date unknown: <https://compu-car.com/en/?p=15978>
- Topdon ArtiDiag Pro: <https://www.topdon.com/products/ArtiDiag-Pro>
- Topdon ArtiDiag800 BT 2: <https://www.topdon.com/products/ArtiDiag800-BT-2>
- Topdon coverage checker; cached 2026-12-06: <https://www.topdon.com/pages/vehicle-coverage>
- Foxwell diagnostic coverage list; cached 2026-12-06: <https://www.foxwelltech.us/support-fun-list.html>
- Thinkcar home page; cached 2026-12-05: <https://www.thinkcar.com/>
- OBDLink, enhanced diagnostics add-ons; cached 2026-12-05: <https://support.obdlink.com/support/solutions/articles/43000705533>
- OBDLink app; cached 2026-12-06: <https://www.obdlink.com/obd-apps/obdlink-app/>
- OBDLink MX+: <https://www.obdlink.com/products/obdlink-mxp/>
- FORScan: vehicles, functions, adapters; cached, date unknown: <https://forscan.org/home.html>
- FORScan Lite, Saudi App Store: <https://apps.apple.com/sa/app/id892347083>
- Vgate vLinker FS USB: <https://vgatemall.com/products-detail/i-19>
- OBDeleven, supported vehicles; cached 2026-12-06: <https://support.obdeleven.com/en/articles/5603309-does-obdeleven-support-my-vehicle>
- desertcart.com.sa, Autel MK808S listing; cached, date unknown: <https://www.desertcart.com.sa/products/598601532-maxicom-mk808s-bidirectional-scan-tool-same-as-mk808bt-pro-mx808s>
- desertcart.com.sa, OBDLink MX+ listing; cached, date unknown: <https://www.desertcart.com.sa/products/100781200-obdlink-mx-obd2-bluetooth-scanner-for-iphone-android-and-windows>
- ZATCA, VAT guideline for the retail sector; cached 2026-12-06: <https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-Retail-Sector-under-VAT-Provisions.pdf>
- SAMA working paper: riyal pegged at SAR 3.75 per USD since 1986: <https://www.sama.gov.sa/en-US/EconomicResearch/WorkingPapers/Saudi%20Arabia%E2%80%99s%20Exchange%20Rate%20Policy%20Its%20Impact%20on%20Historical%20Economic%20Performance.pdf>
- Tried but not readable by the research tools (robots.txt): https://www.amazon.sa/ and https://www.noon.com/saudi-en/ search and product pages.

[autel-coverage]: https://www.autel.com/vehicle-coverage/coverage2
[autel-query]: https://www.autel.com/service/4253.jhtml
[autel-na-region]: https://autel.us/authorized-autel-tools/
[autel-mx900]: https://www.autel.com/mk2/4063.jhtml
[autel-us-mx900]: https://autel.us/product/maxicheck-mx900/
[mx900-manual]: https://autel.us/wp-content/uploads/MaxiCheck_MX900_User_Manual_EN_V2.1.pdf
[autel-cn-2020]: https://www.auteltech.cn/u/cms/wwwcn/202102/04171521fmxa.pdf
[autel-cn-2404]: https://auteltech.cn/u/cms/wwwcn/202404/30104122gmyd.pdf
[autel-cn-2312]: https://www.auteltech.cn/u/cms/wwwcn/202312/12185524m34m.pdf
[autel-ap200]: https://autel.us/?p=642
[ap200-sa]: https://apps.apple.com/sa/app/maxiap-ap200/id1338602548
[bh-home]: https://www.beijing-hyundai.com.cn/
[bh-elantra]: https://elantra.beijing-hyundai.com.cn/
[launch-home]: https://en.cnlaunch.com/
[launch-pro3se-page]: https://cicpus.cnlaunch.com/api/thirds/redirect/goodsInfo?goods_no=341192601
[launch-distributors]: https://en.cnlaunch.com/distributor/
[launch-manual]: https://fcc.report/FCC-ID/XUJX431PROV5/6792819.pdf
[compucar-home]: https://compu-car.com/en/
[compucar-mx900]: https://compu-car.com/en/?p=17391
[compucar-pro3se]: https://compu-car.com/en/?p=15978
[topdon-adpro]: https://www.topdon.com/products/ArtiDiag-Pro
[topdon-ad800]: https://www.topdon.com/products/ArtiDiag800-BT-2
[topdon-coverage]: https://www.topdon.com/pages/vehicle-coverage
[foxwell-coverage]: https://www.foxwelltech.us/support-fun-list.html
[thinkcar]: https://www.thinkcar.com/
[obdlink-addons]: https://support.obdlink.com/support/solutions/articles/43000705533
[obdlink-app]: https://www.obdlink.com/obd-apps/obdlink-app/
[obdlink-mxp]: https://www.obdlink.com/products/obdlink-mxp/
[forscan-home]: https://forscan.org/home.html
[forscan-lite-sa]: https://apps.apple.com/sa/app/id892347083
[vlinker-fs]: https://vgatemall.com/products-detail/i-19
[obdeleven-support]: https://support.obdeleven.com/en/articles/5603309-does-obdeleven-support-my-vehicle
[desertcart-mk808s]: https://www.desertcart.com.sa/products/598601532-maxicom-mk808s-bidirectional-scan-tool-same-as-mk808bt-pro-mx808s
[desertcart-mxp]: https://www.desertcart.com.sa/products/100781200-obdlink-mx-obd2-bluetooth-scanner-for-iphone-android-and-windows
[zatca-vat]: https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-Retail-Sector-under-VAT-Provisions.pdf
[sama-peg]: https://www.sama.gov.sa/en-US/EconomicResearch/WorkingPapers/Saudi%20Arabia%E2%80%99s%20Exchange%20Rate%20Policy%20Its%20Impact%20on%20Historical%20Economic%20Performance.pdf

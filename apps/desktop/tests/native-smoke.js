// Fixed test program embedded only by the native-smoke build feature.
(async () => {
  if (window.__azeoNativeSmokeStarted) return;
  window.__azeoNativeSmokeStarted = true;
  const invoke = window.__TAURI_INTERNALS__.invoke;
  const $ = selector => document.querySelector(selector);
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
  async function until(check, message) {
    const deadline = Date.now() + 30000;
    do { if (await check()) return; await delay(50); } while (Date.now() < deadline);
    throw Error(message + " (" + ($("[role=status]")?.textContent || "startup") + ")");
  }
  function key(el, value) { el.focus(); el.dispatchEvent(new KeyboardEvent("keydown", { key: value, bubbles: true })); }
  function expect(condition, reason) { if (!condition) throw Error(reason); }
  try {
    await until(() => document.querySelectorAll("[role=tab]").length === 2 && $(".paper")?.naturalWidth, "two documents and first raster");
    const tabs = [...document.querySelectorAll("[role=tab]")];
    const pdf = tabs.find(t => t.textContent.includes("PDF"));
    const md = tabs.find(t => t.textContent.includes("MD"));
    expect(document.activeElement === pdf, "active PDF tab receives keyboard focus");
    const initial = $(".paper").src;
    key($(".paper-area"), "PageDown");
    await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page 2") && $(".paper").src !== initial, "PageDown");
    if (navigator.userAgent.includes("Macintosh")) {
      $(".tools button:last-child").click();
      await until(() => invoke("smoke_dismiss_sheet", {discard:false}), "native PDF save sheet");
      await until(() => $("[role=status]").textContent === "Save cancelled", "cancel PDF export");
    }
    await invoke("smoke_select_export");
    $(".tools button:last-child").click();
    await until(() => $("[role=status]").textContent === "Saved Calibration.zip", "selected destination and package export");
    key(pdf, "ArrowLeft");
    await until(() => $("#source") && md.getAttribute("aria-selected") === "true", "tab keyboard navigation");
    const source = $("#source");
    const edited = source.value + "\nEdited in native smoke.";
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(source, edited);
    source.dispatchEvent(new Event("input", { bubbles: true }));
    await until(() => md.querySelector(".dirty"), "dirty Markdown");
    key(md, "ArrowRight");
    await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page 2"), "per-tab page state");
    await invoke("smoke_layout", {compact:true});
    await until(() => getComputedStyle($(".pages")).display === "none", "compact dock");
    expect(document.documentElement.scrollWidth <= innerWidth + 1, "workspace overflows at 200% zoom");
    await invoke("smoke_layout", {compact:false});
    await until(() => getComputedStyle($(".pages")).display !== "none", "expanded dock");
    key(pdf, "ArrowLeft");
    await until(() => $("#source")?.value === edited, "draft restored");
    if (navigator.userAgent.includes("Macintosh")) {
      for (const button of ["#open-document", ".tools button:last-child", ".close-tab"]) {
        if (button === "#open-document") expect(await invoke("smoke_open_shortcut"), "native Cmd+O shortcut");
        else $(button).click();
        await until(() => invoke("smoke_dismiss_sheet", {discard:false}), "native sheet for " + button);
        await until(() => !$(".close-tab").disabled, "resume from sheet");
        expect($("#source")?.value === edited, "cancel preserves draft");
      }
      $(".close-tab").click();
      await until(() => invoke("smoke_dismiss_sheet", {discard:true}), "discard sheet");
      await until(() => document.querySelectorAll("[role=tab]").length === 1, "discard closes only target");
    }
    await invoke("smoke_result", {passed:true, detail:"document tabs, page raster, keyboard navigation, draft retention, responsive layout, devicePixelRatio=" + devicePixelRatio});
  } catch (error) { await invoke("smoke_result", {passed:false, detail:String(error)}); }
})();

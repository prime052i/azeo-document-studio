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
    throw Error(message + " (" + ([...Array.from(document.querySelectorAll("[role=tab], [role=status], [role=alert]"), el=>el.textContent)].filter(Boolean).join(", ") || "startup") + ")");
  }
  function key(el, value) { el.focus(); el.dispatchEvent(new KeyboardEvent("keydown", { key: value, bubbles: true })); }
  function expect(condition, reason) { if (!condition) throw Error(reason); }
  try {
    await until(() => document.querySelectorAll("[role=tab]").length === 2 && $(".paper")?.naturalWidth, "two documents and first raster");
    const tabs = [...document.querySelectorAll("[role=tab]")];
    const pdf = tabs.find(t => t.textContent.includes("PDF"));
    const md = tabs.find(t => t.textContent.includes("MD"));
    const nativeMenu = (id, perform=false) => invoke("smoke_menu_command", {id, perform});
    const mac = navigator.userAgent.includes("Macintosh");
    const home = [...document.querySelectorAll(".ribbon-tabs button")].find(b => b.textContent === "Home");
    expect(document.activeElement === $(".paper-area"), "opened PDF receives keyboard focus");
    expect(mac ? !$(".ribbon-tabs") : home.getAttribute("aria-expanded") === "false", "platform menu presentation");
    expect(!$(".tools"), "document tools start collapsed");
    async function openTools() {
      if (mac) {
        await until(() => nativeMenu("documentTools"), "native document tools enabled");
        await nativeMenu("documentTools", true);
      } else home.click();
      await until(() => $(".tools") && (mac ? !$(".ribbon-tabs") : home.getAttribute("aria-expanded") === "true"), "open document tools");
    }
    if (pdf?.textContent.includes("Workspace sample.pdf")) {
      const box = () => $(".paper-area").getBoundingClientRect();
      const defaultHeight = box().height;
      await openTools();
      await until(() => box().height < defaultHeight - 30, "document tools expand");
      const expandedHeight = box().height;
      const edit = [...document.querySelectorAll(".viewer-bar button")].find(b => b.textContent === "Edit PDF");
      edit.click();
      await until(() => $(".inspector select"), "show inspector");
      $(".inspector select").value = "note";
      $(".inspector select").dispatchEvent(new Event("change",{bubbles:true}));
      await until(() => $(".inspector input[maxlength='4096']"), "note input");
      const note = $(".inspector input[maxlength='4096']");
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(note,"Keep this note");
      note.dispatchEvent(new Event("input",{bubbles:true}));
      const previousWidth = box().width;
      if (navigator.userAgent.includes("Macintosh")) await nativeMenu("focusView", true);
      else $(".focus-toggle").click();
      await until(() => $("main.focus-view") && document.activeElement === $(".paper-area") &&
        box().width > previousWidth && box().height > defaultHeight, "Focus view enlarges and focuses the page");
      expect(!$(".pages").getClientRects().length && !$(".inspector").getClientRects().length &&
        !$(".region-selector"), "panels and annotation overlay tucked away");
      const focusedSize = [box().width, box().height];
      key($(".paper-area"), "Escape");
      await until(() => !$(".inspector").hidden && $(".region-selector") &&
        $(".inspector input[maxlength='4096']")?.value === "Keep this note", "restored pending note and annotation tool");
      $(".focus-toggle").click();
      await until(() => document.activeElement === $(".paper-area") && $("main.focus-view"), "refocus document");
      key(document.activeElement, "PageDown");
      await until(() => $(".paper")?.alt.endsWith("page 2") && $(".text-layer text")?.textContent.includes("Observer notes"), "keyboard page navigation");
      if (navigator.userAgent.includes("Macintosh")) await invoke("smoke_capture_editor");
      md.click();
      await until(() => $("#source") && !$("main.focus-view"), "Markdown has independent view state");
      const source = $("#source");
      const draft = source.value + "Draft retained";
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value").set.call(source,draft);
      source.dispatchEvent(new Event("input",{bubbles:true}));
      $(".focus-toggle").click();
      await until(() => document.activeElement === source && source.value.endsWith("Draft retained"), "typing target and draft preserved");
      pdf.click();
      await until(() => $("main.focus-view") && $(".paper")?.alt.endsWith("page 2"), "return to focused PDF");
      key($(".paper-area"),"Escape");
      await until(() => !$("main.focus-view") && $(".pages").getClientRects().length && $(".tools") &&
        $(".inspector").getClientRects().length, "Escape restores the layout");
      md.click(); await until(() => $("main.focus-view") && $("#source").value.endsWith("Draft retained"), "Markdown draft survives tab switch");
      await invoke("smoke_result", {passed:true,detail:
        "PDF and Markdown focus, restored layouts and draft. PDF canvas heights expanded/collapsed/focus " +
        [expandedHeight,defaultHeight,focusedSize[1]].join("/") + ", widths with both docks/focus " + [previousWidth,focusedSize[0]].join("/")});
      return;
    }
    await openTools();
    if (pdf?.textContent.includes("Menu sample.pdf")) {
      if (mac) {
        const toolbar = $('.mac-pdf-bar');
        const control = label => [...toolbar.querySelectorAll("button")].find(button => button.textContent === label);
        expect(toolbar.scrollWidth <= toolbar.clientWidth + 1 && toolbar.clientHeight <= 52, "one compact toolbar row");
        const pageWidth = () => $(".paper-stage").getBoundingClientRect().width;
        const scaleSelect = toolbar.querySelector('select[aria-label="Zoom"]');
        scaleSelect.value = "100";
        scaleSelect.dispatchEvent(new Event("change",{bubbles:true}));
        await until(() => Math.abs(pageWidth()-$(".text-layer").viewBox.baseVal.width)<1, "100 percent page width");
        const startingWidth = pageWidth();
        await until(() => !toolbar.querySelector('[aria-label="Zoom in"]').disabled, "page scale ready");
        toolbar.querySelector('[aria-label="Zoom in"]').click();
        await until(() => pageWidth() > startingWidth, "toolbar zoom enlarges page");
        toolbar.querySelector('[aria-label="Zoom out"]').click();
        await until(() => Math.abs(pageWidth()-startingWidth)<1, "toolbar zoom reduces page");
        await nativeMenu("fit", true);
        expect(control("Compare").disabled, "toolbar comparison requires two PDFs");
        control("Markup").click();
        await until(() => $('[role=menuitem]') === document.activeElement, "toolbar menu keyboard focus");
        key(document.activeElement,"Escape");
        await until(() => !$('[role=menu]') && document.activeElement === control("Markup"), "restore toolbar focus");
        control("Markup").click();
        await until(() => $('[role=menuitem]'), "reopen Markup menu");
        [...document.querySelectorAll('[role=menuitem]')].find(button => button.textContent === "Add Note").click();
        await until(() => $(".pdf-editor select")?.value === "note", "toolbar opens note inspector");
        control("Forms").click();
        await until(() => $(".pdf-editor select")?.value === "form", "toolbar opens form inspector");
        await invoke("smoke_layout",{compact:true});
        await until(() => !control("Markup") && toolbar.scrollWidth <= toolbar.clientWidth + 1, "compact toolbar fits without wrapping");
        control("More").click();
        await until(() => [...document.querySelectorAll('[role=menuitem]')].some(button => button.textContent === "Add Note"), "compact toolbar keeps markup");
        key(document.activeElement,"Escape");
        await invoke("smoke_layout",{compact:false});
        await until(() => control("Markup"), "restore wide toolbar");
        const commands = await invoke("workspace_ready");
        for (const {id} of commands) {
          expect(typeof await nativeMenu(id) === "boolean", "native menu path for " + id);
        }
      }
      const category = name => [...document.querySelectorAll(".ribbon-tabs button")].find(b => b.textContent === name);
      const command = id => document.querySelector('[data-command="' + id + '"]');
      async function choose(group, id) {
        if (mac) {
          await until(() => nativeMenu(id), "enabled native " + id);
          await nativeMenu(id, true);
        } else {
          category(group).click();
          await until(() => command(id) && !command(id).disabled, "enabled ribbon " + id);
          command(id).click();
        }
      }
      await choose("Review", "note");
      await until(() => $(".pdf-editor select")?.value === "note", "note inspector");
      expect(mac ? !await nativeMenu("compare") : command("compare").disabled, "compare needs a second PDF");
      const thumbnail = $('.pages button[aria-label="Page 2"]');
      thumbnail.focus();
      thumbnail.dispatchEvent(new KeyboardEvent("keydown", {key:"F10", shiftKey:true, bubbles:true}));
      await until(() => $('[role=menuitem]') === document.activeElement, "keyboard thumbnail context menu");
      const contextCrop = [...document.querySelectorAll('[role=menuitem]')].find(b => b.textContent === (mac ? "Crop Page…" : "Crop page"));
      contextCrop.click();
      await until(() => $(".pdf-editor select")?.value === "crop" && $(".paper")?.alt.endsWith("page 2"), "context command targets selected page");
      pdf.dispatchEvent(new MouseEvent("contextmenu",{bubbles:true,clientX:150,clientY:70}));
      await until(() => $('[role=menu]'), "tab context menu");
      key($('[role=menuitem]:not(:disabled)'), "Escape");
      await until(() => !$('[role=menu]') && document.activeElement === pdf, "dismiss and restore tab focus");
      if (navigator.userAgent.includes("Macintosh")) await invoke("smoke_capture_editor");
      if (navigator.userAgent.includes("Macintosh")) {
        await until(() => nativeMenu("lastPage"), "native page menu enabled");
        await nativeMenu("lastPage", true);
        await until(() => $(".paper")?.alt.endsWith("page 3"), "native last page");
        await until(async () => !await nativeMenu("nextPage"), "native page boundary");
        await nativeMenu("encrypt", true);
        await until(() => $("dialog[open] select")?.value === "encrypt", "native protection menu");
        await until(async () => !await nativeMenu("close"), "modal blocks document menus");
        [...document.querySelectorAll("dialog button")].find(b => b.textContent === "Close").click();
        await until(() => nativeMenu("word-semantic"), "native convert menu restored");
        await invoke("smoke_select_export"); await nativeMenu("word-semantic", true);
      } else {
        category("Convert").click();
        await until(() => command("word-semantic"), "convert ribbon");
        await invoke("smoke_select_export"); command("word-semantic").click();
      }
      await until(() => $("footer [role=status]").textContent === "Saved Calibration.docx", "direct Word export");
      const heightWithTabs = $(".paper-area").getBoundingClientRect().height;
      md.click(); await choose("View", "split"); await until(() => $(".preview-pane") && $("#source"), "Markdown split");
      await choose("Help", "guide"); await until(() => $("#guide-title"), "offline guide");
      if (mac) {
        $(".workspace-guide button").click();
        await choose("File","close");
        await until(() => !$(".tab-bar") && $(".mac-pdf-bar") && $(".paper")?.alt.startsWith("Menu sample.pdf"), "single PDF keeps its toolbar and releases the tab row");
        expect(!document.querySelector("main > header") && document.activeElement === $(".paper-area"), "remaining PDF receives focus");
        const singleHeight = $(".paper-area").getBoundingClientRect().height;
        expect($("#document-panel").getAttribute("aria-label") === "Menu sample.pdf", "single document has an accessible name");
        expect(singleHeight > heightWithTabs, "closing the second tab gives the PDF more vertical space");
        await choose("File","close");
        await until(() => $(".empty #open-document:not(:disabled)"), "return to welcome screen");
        expect(!$(".ribbon-tabs") && !$(".tools"), "welcome screen uses only the native menus");
        await invoke("smoke_capture_editor");
      }
      await invoke("smoke_result", {passed:true, detail:"Platform menus, document tools, native PDF commands, Word output, Markdown views and Help"}); return;
    }
    if (md?.textContent.includes("Diagnostic fixture.md")) {
      await until(()=>$("[role=alert]")?.textContent.includes("The PDF page tree could not be read"),"specific input error");
      expect($(".paper").naturalWidth > 0,"valid PDF remains open");
      await invoke("smoke_result",{passed:true,detail:"Truncated input reported with a specific reason; valid PDF remains open"});return;
    }
    if (pdf?.textContent.includes("Large viewer sample.pdf")) {
      expect($(".pages").hidden && $("footer").textContent.includes("reading mode"), "large PDF opens with room to read");
      if (navigator.userAgent.includes("Macintosh")) {
        await until(() => nativeMenu("find"), "reading mode find");
        for (const id of ["print","encrypt","rotate","word-semantic"]) expect(!await nativeMenu(id), "reading mode disables " + id);
      }
      const pageIsReady = number => $(".paper")?.naturalWidth > 0 &&
        $(".paper").alt.endsWith(", page " + number) &&
        $(".text-layer text")?.textContent === "Reader qualification page " + number;
      await until(() => pageIsReady(1), "first page image and selectable text");
      for (const page of [510, 1020, 2500, 5000]) {
        const input = $('[aria-label="Go to page"]');
        input.value = String(page);
        input.form.requestSubmit();
        await until(() => pageIsReady(page), "image and text on page " + page);
        expect(document.querySelectorAll("nav.pages button").length <= 24, "bounded thumbnails");
      }
      expect(![...document.querySelectorAll("button")].some(b => b.textContent === "Edit PDF"), "reading mode");
      [...document.querySelectorAll("button")].find(b => b.textContent === "Find").click();
      await until(() => $('[aria-label="Find text on current page"]'), "current page search field");
      const search = $('[aria-label="Find text on current page"]');
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(search, "5000");
      search.dispatchEvent(new Event("input", {bubbles:true}));
      await until(() => $(".find-bar")?.textContent.includes("1 of 1"), "current page find");
      await until(() => $('[role=alert]')?.textContent.includes("up to 5,000 pages"), "over-limit PDF message");
      await invoke("smoke_result", {passed:true, detail:"5,000-page PDF opened. Verified pages 1, 510, 1020, 2500 and 5000, bounded thumbnails and current-page Find."});
      return;
    }
    const original = tabs.find(t => t.textContent.includes("Compare original.pdf"));
    if (original) {
      original.click();
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      await until(() => button("Compare PDF…") && !button("Compare PDF…").disabled, "enable comparison");
      button("Compare PDF…").click();
      await until(() => button("Compare pages"), "open comparison");
      button("Compare pages").click();
      await until(() => $("dialog tbody")?.textContent.includes("Appearance"), "display comparison");
      const rows = [...document.querySelectorAll("dialog tbody tr")].map(tr=>[...tr.children].map(td=>td.textContent).join("|"));
      expect(rows.join(";") === "—|1|added|—;1|2|unchanged|—;2|3|changed|Appearance","aligned page transitions");
      await invoke("smoke_result", {passed:true, detail:"Two native PDF tabs compared across an insertion"}); return;
    }
    if (pdf?.textContent.match(/(Sign|Verify) sample\.pdf/)) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      button("Certificates…").click();
      await until(() => $("dialog[open] select"), "open certificate panel");
      if (pdf.textContent.includes("Verify")) {
        for (const checkbox of document.querySelectorAll("dialog input[type=checkbox]")) checkbox.click();
        button("Verify signatures").click();
        await until(() => $("dialog dd") && $("dialog").textContent.includes("verified from supplied list"), "offline trust and CRL evidence");
        expect([...document.querySelectorAll("dialog dd")].some(dd => dd.textContent === "trusted"), "local trust");
      } else {
        const select = $("dialog select");
        Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(select, "sign");
        select.dispatchEvent(new Event("change", {bubbles:true}));
        await until(() => $("dialog input[type=password]"), "passphrase input");
        $("dialog input[type=password]").value = "fixture-password";
        await invoke("smoke_select_export");
        button("Choose identity and save…").click();
        await until(() => $("footer [role=status]").textContent === "Saved Signed-copy.pdf", "save signed copy");
      }
      await invoke("smoke_result", {passed:true, detail:"Native certificate operation completed"}); return;
    }
    if (pdf?.textContent.includes("Privacy sample.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      button("PDF privacy…").click();
      await until(()=>$("dialog[open] select"),"open privacy panel");
      const select=$("dialog select");
      Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,"value").set.call(select,"encrypt");
      select.dispatchEvent(new Event("change",{bubbles:true}));
      await until(()=>$("dialog input[type=password]"),"open password inputs");
      const fields=document.querySelectorAll("dialog input[type=password]");
      fields[0].value="open-sample";fields[1].value="owner-sample";
      await invoke("smoke_select_export");button("Save protected PDF…").click();
      await until(()=>$("footer [role=status]").textContent==="Saved Privacy-copy.pdf","saved encrypted PDF");
      button("PDF privacy…").click();
      await until(()=>button("Add region") && !button("Add region").disabled,"source preview");
      const bounds=document.querySelectorAll("dialog .region-values input");
      for(const [i,n] of ["10","45","80","58"].entries()){
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(bounds[i],n);
        bounds[i].dispatchEvent(new Event("input",{bubbles:true}));
      }
      button("Add region").click();
      await until(()=>!button("Save redacted PDF…").disabled,"added region");
      await invoke("smoke_select_export");button("Save redacted PDF…").click();
      await until(()=>$("footer [role=status]").textContent==="Saved Redacted-copy.pdf","saved redacted PDF");
      await invoke("smoke_result",{passed:true,detail:"Native password and image-only redaction Save As"});return;
    }
    if (pdf?.textContent.includes("Form sample.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      const change = (el,v) => {
        Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),"value").set.call(el,v);
        el.dispatchEvent(new Event(el.tagName==="SELECT" ? "change" : "input",{bubbles:true}));
      };
      button("Edit PDF").click();
      await until(()=>$(".pdf-editor select"),"open editor"); change($(".pdf-editor select"),"form");
      const input=()=>$(".pdf-editor input[maxlength='16']");
      await until(()=>input()?.value==="OLD","form field list");
      change(input(),"Pump 04"); $(".pdf-editor input[type=checkbox]").click();
      button("Apply form changes").click();
      await until(()=>!button("Save edited PDF as…").disabled && pdf.querySelector(".dirty"),"flattened form");
      await invoke("smoke_select_export");button("Save edited PDF as…").click();
      await until(()=>$("footer [role=status]").textContent==="Saved Calibration-edited.pdf","saved flattened form");
      await until(()=>$(".pdf-editor").textContent.includes("This document has no interactive fields."),"inspect flattened revision");
      await invoke("smoke_result",{passed:true,detail:"Changed a form value, flattened and saved copy"});return;
    }
    if (pdf?.textContent.includes("Layered sample.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      const change = (el,v) => {
        Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),"value").set.call(el,v);
        el.dispatchEvent(new Event(el.tagName==="SELECT" ? "change":"input",{bubbles:true}));
      };
      button("Edit PDF").click();
      await until(()=>$(".pdf-editor select"),"open editor");
      change($(".pdf-editor select"),"objects");
      await until(()=>$(".pdf-editor input[maxlength='512']")?.value==="Old line","text inventory");
      $(".pdf-editor input[type=checkbox]").click();
      await until(()=>$(".pdf-editor textarea"),"reflow controls");
      change($(".pdf-editor textarea"),"Alpha Beta Gamma");
      for(const [i,v] of ["10","10","35","23"].entries())
        change(document.querySelectorAll(".region-values input")[i],v);
      button("Apply object edit").click();
      await until(()=>!button("Undo PDF edit").disabled,"reflow revision");
      change($(".pdf-editor select"),"layers");
      await until(()=>$(".pdf-editor input[type=checkbox]")?.checked,"visible layer");
      $(".pdf-editor input[type=checkbox]").click();
      await until(()=>$(".pdf-editor input[type=checkbox]")?.checked===false && !button("Save edited PDF as…").disabled,"hidden layer");
      await invoke("smoke_select_export");button("Save edited PDF as…").click();
      await until(()=>$("footer [role=status]").textContent==="Saved Calibration-edited.pdf","saved layered revision");
      await invoke("smoke_result",{passed:true,detail:"Reflow and layer visibility edited in the native workspace"}); return;
    }
    if (pdf?.textContent.includes("Object sample.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      const change = (el,v) => {
        Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),"value").set.call(el,v);
        el.dispatchEvent(new Event(el.tagName==="SELECT" ? "change" : "input",{bubbles:true}));
      };
      button("Edit PDF").click();
      await until(() => $(".pdf-editor select"),"open editor");
      change($(".pdf-editor select"),"objects");
      const input=()=>$(".pdf-editor input[maxlength='512']");
      await until(()=>input()?.value==="CHANNEL 08","discover source text");
      change(input(),"INPUT 04");
      button("Apply object edit").click();
      await until(()=>input()?.value==="INPUT 04" && !button("Undo PDF edit").disabled,"edited occurrence");
      button("Undo PDF edit").click();
      await until(()=>input()?.value==="CHANNEL 08" && !button("Redo PDF edit").disabled,"undo source edit");
      button("Redo PDF edit").click();
      await until(()=>input()?.value==="INPUT 04","redo source edit");
      await invoke("smoke_select_export"); button("Save edited PDF as…").click();
      await until(()=>$("footer [role=status]").textContent==="Saved Calibration-edited.pdf","saved object edit");
      await invoke("smoke_result",{passed:true,detail:"Text occurrence edited, undone, redone and saved"});
      return;
    }
    if (pdf?.textContent.includes("Print sample.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      button("Print setup…").click();
      await until(() => $("dialog[open]"),"native print setup");
      const layout = $("dialog label:nth-of-type(2) select");
      Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,"value").set.call(layout,"booklet");
      layout.dispatchEvent(new Event("change",{bubbles:true}));
      await until(() => $("dialog p")?.textContent.includes("short edge"),"booklet duplex instructions");
      await invoke("smoke_select_export"); button("Save print PDF…").click();
      await until(() => $("footer [role=status]").textContent === "Saved Review-print.pdf","saved print copy");
      await invoke("smoke_result",{passed:true,detail:"Native booklet print setup, Save As and original retention"});
      return;
    }
    if (md?.textContent.includes("Source report.docx")) {
      md.click();
      await until(() => $("#source")?.value.includes("Calibration review"), "imported Markdown");
      expect(md.querySelector(".dirty"), "import opens as an unsaved draft");
      const edit = $("#source");
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(edit, edit.value+"\nAdded measurement");
      edit.dispatchEvent(new Event("input",{bubbles:true}));
      const button = label => [...document.querySelectorAll(".tools button")].find(b => b.textContent === label);
      for (const format of ["html","epub"]) {
        const select = $(".tools select");
        Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,"value").set.call(select,format);
        select.dispatchEvent(new Event("change",{bubbles:true}));
        await invoke("smoke_select_export"); button("Export Markdown…").click();
        await until(() => $("footer [role=status]").textContent === "Saved Review."+format, "published draft");
        expect(md.querySelector(".dirty") && md.textContent.includes("Source report.docx"), "publication retains draft");
      }
      await invoke("smoke_select_export");
      if (mac) await nativeMenu("save", true);
      else button("Save as…").click();
      await until(() => md.textContent.includes("Review-copy.md") && !md.querySelector(".dirty"), "saved Markdown copy");
      await invoke("smoke_result",{passed:true,detail:"Office import, edited draft, HTML, EPUB and Markdown Save As"});
      return;
    }
    if (tabs.every(t => t.textContent.includes("PDF"))) {
      const active = $('[role=tab][aria-selected="true"]');
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      const value = (el,v) => {
        Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), "value").set.call(el,v);
        el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input",{bubbles:true}));
      };
      const choose = async tool => {
        value($('.pdf-editor select[aria-label="PDF edit tool"]'),tool);
        await until(() => $('.pdf-editor select[aria-label="PDF edit tool"]').value === tool, "choose edit tool");
      };
      const apply = async label => {
        const src = $(".paper")?.src;
        button(label).click();
        await until(() => $(".paper")?.naturalWidth && $(".paper").src !== src && !$(".pdf-editor").disabled, "revision after " + label);
      };
      expect(active.textContent.includes("Calibration.pdf"), "primary editable PDF");
      button("Edit PDF").click();
      await until(() => button("Rotate right"), "native PDF edit controls");
      const width = $(".paper").naturalWidth;
      button("Rotate right").click();
      await until(() => button("Cancel operation"), "cancellable edit");
      button("Cancel operation").click();
      await until(() => $("footer [role=status]").textContent === "Operation cancelled", "edit cancellation");
      expect(!active.querySelector(".dirty") && $(".paper").naturalWidth === width, "cancel preserves PDF revision");
      await apply("Rotate right");
      expect(active.querySelector(".dirty") && $(".paper").naturalWidth !== width, "rotated visible revision");
      await apply("Undo PDF edit");
      expect(!active.querySelector(".dirty") && $(".paper").naturalWidth === width, "undo returns original and clears dirty");
      await apply("Redo PDF edit"); await apply("Undo PDF edit");
      await choose("highlight"); await apply("Apply");
      key($(".paper-area"),"PageDown");
      await until(() => $(".paper")?.alt.endsWith("page 2") && $(".paper").naturalWidth, "page two for note");
      await choose("note");
      value($(".pdf-editor label input[maxlength='4096']"),"Check value");
      await until(() => !button("Apply").disabled,"note ready");
      if (navigator.userAgent.includes("Macintosh")) {
        await delay(200);
        await invoke("smoke_capture_editor");
      }
      await apply("Apply");
      await choose("crop");
      await apply("Apply");
      await choose("arrange");
      value($(".pdf-editor input[maxlength='500']"), "2,2"); button("Apply").click();
      await until(() => $(".pdf-editor [role=alert]")?.textContent.includes("once"),"invalid page order refused");
      value($(".pdf-editor input[maxlength='500']"), "2,1"); await apply("Apply");
      await until(() => $(".viewer-bar").textContent.includes("of 2"),"page subset");
      await choose("merge"); await apply("Apply");
      await until(() => $(".viewer-bar").textContent.includes("of 3"),"merged page count");
      await invoke("smoke_select_export"); button("Save edited PDF as…").click();
      await until(() => $("footer [role=status]")?.textContent === "Saved Calibration-edited.pdf" && !active.querySelector(".dirty"), "atomic PDF save");
      await apply("Undo PDF edit");
      expect(active.querySelector(".dirty"), "undo away from saved revision marks dirty");
      await apply("Redo PDF edit");
      expect(!active.querySelector(".dirty"), "redo to saved revision clears dirty");
      await invoke("smoke_result",{passed:true, detail:"PDF rotation, rendered revisions, undo/redo, crop, highlight, note, reorder/extract, merge and atomic Save As"});
      return;
    }
    const office = pdf.textContent.match(/(Word|Excel) (semantic|fixed|us|de)\.pdf/);
    if (office || pdf.textContent.includes("PowerPoint study.pdf")) {
      const profile = office ? office[1].toLowerCase()+"-"+office[2] : "powerpoint";
      const extension = office ? (office[1] === "Word" ? "docx" : "xlsx") : "pptx";
      const select = $(".tools label select");
      expect(select, "worker advertises Office export");
      Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(select, profile);
      select.dispatchEvent(new Event("change", {bubbles:true}));
      await until(() => select.value === profile, "select Office profile");
      const exportOffice = async () => { await invoke("smoke_select_export"); $(".tools .output-action").click(); };
      await exportOffice();
      const cancel = () => [...document.querySelectorAll("button")].find(b => b.textContent === "Cancel operation");
      await until(cancel,"Office export cancellation available"); cancel().click();
      await until(() => $("footer [role=status]").textContent === "Operation cancelled","Office export cancelled");
      await exportOffice();
      await until(() => $("footer [role=status]").textContent === "Saved Calibration."+extension,"Office export saved");
      await invoke("smoke_result", {passed:true, detail:"Cancelled and exported "+profile});
      return;
    }
    if (pdf.textContent.includes("French scan.pdf")) {
      const button = label => [...document.querySelectorAll("button")].find(b => b.textContent === label);
      const value = (el, text, event) => {
        Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), "value").set.call(el, text);
        el.dispatchEvent(new Event(event, {bubbles:true}));
      };
      const status = () => $("footer [role=status]").textContent;
      button("Edit PDF").click();
      await until(() => $(".pdf-editor option[value=ocr]"), "offline OCR capability");
      value($('.pdf-editor select[aria-label="PDF edit tool"]'), "ocr", "change");
      await until(() => $(".pdf-editor label select"), "OCR language choice");
      value($(".pdf-editor label select"), "fra", "change");
      button("Apply").click();
      await until(() => button("Cancel operation"), "OCR cancellation available");
      button("Cancel operation").click();
      await until(() => status() === "Operation cancelled", "cancel OCR");
      expect(!pdf.querySelector(".dirty"), "cancel preserves source");
      button("Apply").click();
      await until(() => status() === "Applied PDF edit", "OCR edit completed");
      button("Find").click();
      await until(() => $(".find-bar input"), "search input");
      value($(".find-bar input"), "française", "input");
      await until(() => $(".find-bar span")?.textContent === "1 of 1", "one accented search result");
      value($('.pdf-editor select[aria-label="PDF edit tool"]'), "ocr", "change");
      await until(() => $(".pdf-editor label select"), "repeat language choice");
      value($(".pdf-editor label select"), "fra", "change");
      button("Apply").click();
      await until(() => status() === "OCR found no additional text.", "repeat OCR");
      await invoke("smoke_select_export"); button("Save edited PDF as…").click();
      await until(() => status() === "Saved Calibration-edited.pdf", "save searchable copy");
      await invoke("smoke_result", {passed:true, detail:"French OCR, cancellation, search, duplicate check and Save As"});
      return;
    }
    if (["Figure study.pdf","Table study.pdf","Equation study.pdf"].some(name => pdf.textContent.includes(name))) {
      await invoke("smoke_select_export");
      $(".tools .output-action").click();
      await until(() => $("footer [role=status]").textContent === "Saved Calibration.zip", "figure package export");
      await invoke("smoke_result", {passed:true, detail:"Native Markdown package exported with structured evidence"});
      return;
    }
    if (pdf.textContent.includes("Layout study.pdf")) {
      const option = [...document.querySelectorAll(".tools label")].find(label => label.textContent.includes("Include reading order"));
      expect(option, "frozen worker advertises its layout capability");
      option.querySelector("input").click();
      await invoke("smoke_select_export");
      $(".tools .output-action").click();
      await until(() => $("footer [role=status]").textContent === "Saved Calibration.zip", "layout package export");
      await invoke("smoke_result", {passed:true, detail:"Native layout profile selected and exported"});
      return;
    }
    if (pdf.textContent.includes("100 pages.pdf")) {
      const cold = [], warm = [];
      const indices = [1, 20, 39, 59, 79, 99, 80, 60, 40, 19];
      for (const timings of [cold, warm]) {
        for (const page of indices) {
          const start = performance.now();
          const button = $('.pages button[aria-label="Page ' + (page+1) + '"]');
          button.scrollIntoView({block:"center"}); button.click();
          await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page " + (page+1))
            && $(".text-layer text")?.textContent === "Navigation benchmark page " + (page+1), "render benchmark page");
          timings.push(Math.round(performance.now()-start));
        }
      }
      await invoke("smoke_result", {passed:true, detail:JSON.stringify({ cold, warm, intervalMs:50, pages:100 })});
      return;
    }
    function setValue(el, value, event) {
      Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), "value").set.call(el, value);
      el.dispatchEvent(new Event(event, {bubbles:true}));
    }
    const initial = $(".paper").src;
    key($(".paper-area"), "PageDown");
    await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page 2") && $(".paper").src !== initial, "PageDown");
    await until(() => $(".thumbnail img")?.naturalWidth && $(".text-layer text")?.textContent.includes("Café -0.82"), "thumbnail and selection layer");
    const sidebarToggle = $('[aria-controls="pdf-navigation"]');
    sidebarToggle.click();
    await until(() => $(".pages").hidden && sidebarToggle.getAttribute("aria-expanded") === "false", "collapse thumbnails");
    sidebarToggle.click();
    await until(() => !$(".pages").hidden && $(".thumbnail img")?.naturalWidth, "restore thumbnails");
    const thumb = $(".thumbnail img");
    expect(thumb.getBoundingClientRect().height <= thumb.parentElement.getBoundingClientRect().height + 1, "thumbnail stays in its page row");
    [...document.querySelectorAll(".viewer-bar button")].find(b => b.textContent === "Find").click();
    await until(() => $(".find-bar input"), "find field");
    setValue($(".find-bar input"), "CAFÉ -0.82", "input");
    await until(() => $(".find-bar span").textContent === "1 of 2" && document.querySelectorAll(".matches rect").length === 9, "case-insensitive matches and glyph highlights");
    $('.find-bar button[aria-label="Next match"]').click();
    await until(() => $(".find-bar span").textContent === "2 of 2", "next match");
    const glyphs = $(".text-layer text").children;
    const range = document.createRange();
    range.setStart(glyphs[0].firstChild, 0); range.setEnd(glyphs[9].firstChild, 1);
    const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    expect(selection.toString() === "Café -0.82", "WebKit selects the native phrase including its generated space");
    const clipboard = new DataTransfer();
    glyphs[0].dispatchEvent(new ClipboardEvent("copy", {bubbles:true, cancelable:true, clipboardData:clipboard}));
    expect(clipboard.getData("text/plain") === "Café -0.82", "copy handler writes the selected text");
    selection.removeAllRanges();
    key($(".find-bar input"), "Escape");
    await until(() => !$(".find-bar"), "dismiss search");
    setValue($(".pages select"), "outline", "change");
    await until(() => $(".pages button")?.textContent === "Measurements", "read local outline");
    key($(".paper-area"), "Home");
    await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page 1"), "return to page one");
    $(".pages button").click();
    await until(() => $(".paper")?.naturalWidth && $(".paper").alt.endsWith("page 2"), "bookmark destination");
    setValue($(".viewer-bar select"), "actual", "change");
    await until(() => $(".raster-tile img")?.naturalWidth === 600, "visible detail tile");
    setValue($(".viewer-bar select"), "fit", "change");
    setValue($(".pages select"), "pages", "change");
    if (navigator.userAgent.includes("Macintosh")) {
      $(".tools .output-action").click();
      await until(() => invoke("smoke_dismiss_sheet", {discard:false}), "native PDF save sheet");
      await until(() => $("[role=status]").textContent === "Save cancelled", "cancel PDF export");
    }
    await invoke("smoke_select_export");
    $(".tools .output-action").click();
    await until(() => $("footer button")?.textContent === "Cancel operation", "cancellable export");
    $("footer button").click();
    await until(() => $("[role=status]").textContent === "Operation cancelled", "export cancellation");
    await invoke("smoke_check_cancelled_export");
    await invoke("smoke_select_export");
    $(".tools .output-action").click();
    await until(() => $("[role=status]").textContent === "Saved Calibration.zip", "selected destination and package export");
    key(pdf, "ArrowLeft");
    await until(() => $("#source") && md.getAttribute("aria-selected") === "true", "tab keyboard navigation");
    setValue($(".editor-bar select"), "split", "change");
    await until(() => $(".md-preview th")?.textContent === "Phase" && $(".md-preview math")
      && $(".md-picture img")?.naturalWidth === 7, "structured table, MathML and relative PNG");
    expect(!$(".md-preview script") && !window.unsafeMarkdown && !$('.md-preview img[src^="http"]'), "safe offline Markdown preview");
    await until(() => $(".md-preview").textContent.includes("Preview supports relative PNG"), "remote image refused");
    if (navigator.userAgent.includes("Macintosh")) await invoke("smoke_capture_editor");
    $(".md-block").click();
    expect($("#source").value.substring($("#source").selectionStart,$("#source").selectionEnd) === "# Review", "split selects mapped block");
    setValue($(".editor-bar select"), "visual", "change");
    await until(() => $(".md-preview h1 [contenteditable]"), "visual heading editor");
    const heading = $(".md-preview h1 [contenteditable]");
    heading.focus(); heading.textContent = "Reviewed"; heading.dispatchEvent(new InputEvent("input",{bubbles:true}));
    await until(() => md.querySelector(".dirty"), "visual edit updates source");
    $(".editor-bar button").click();
    await until(() => $(".md-preview h1").textContent === "Review", "undo visual edit");
    $(".editor-bar button:last-of-type").click();
    await until(() => $(".md-preview h1").textContent === "Reviewed", "redo visual edit");
    const cell = $(".md-preview tbody tr td:last-child [contenteditable]");
    cell.textContent = "3"; cell.dispatchEvent(new InputEvent("input",{bubbles:true}));
    const tool = label => [...document.querySelectorAll(".inline-tool")].find(b => b.textContent === label);
    tool("Edit equation").click();
    await until(() => $(".md-properties textarea"), "equation property dialog");
    setValue($(".md-properties textarea"), "x^3", "input");
    $(".md-properties button.primary").click();
    await until(() => !$(".md-properties") && $(".md-preview math")?.textContent.includes("3"), "updated equation renders");
    tool("Image properties").click();
    await until(() => $(".md-properties input"), "image property dialog");
    setValue($(".md-properties label:nth-of-type(2) input"), "Figure", "input");
    $(".md-properties button.primary").click();
    await until(() => $(".md-picture img")?.alt === "Figure", "updated alternative text");
    setValue($(".editor-bar select"), "source", "change");
    await until(() => $("#source")?.value.startsWith("# Reviewed\n"), "source reflects visual edit");
    await invoke("smoke_select_export");
    $(".tools .output-action").click();
    await until(() => $("footer [role=status]")?.textContent === "Saved Review-copy.md", "native Markdown Save As");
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
      for (const button of ["#open-document", ".tools .output-action", ".close-tab"]) {
        if (button === "#open-document") expect(await invoke("smoke_open_shortcut"), "native Cmd+O shortcut");
        else $(button).click();
        await until(() => invoke("smoke_dismiss_sheet", {discard:false}), "native sheet for " + button);
        await until(() => !$(".close-tab").disabled, "resume from sheet");
        expect($("#source")?.value === edited, "cancel preserves draft");
      }
      $(".close-tab").click();
      await until(() => invoke("smoke_dismiss_sheet", {discard:true}), "discard sheet");
      await until(() => !$(".tab-bar") && $(".paper")?.alt.startsWith("Calibration.pdf") && $("#document-panel")?.getAttribute("aria-label") === "Calibration.pdf", "discard closes only target and keeps the remaining PDF");
    }
    await invoke("smoke_result", {passed:true, detail:"document tabs, thumbnails, outline, two search results, glyph highlights, text selection, detail tile, Markdown split and visual editing, math, table, image, undo/redo, Save As, keyboard navigation, draft retention, responsive layout, devicePixelRatio=" + devicePixelRatio});
  } catch (error) { await invoke("smoke_result", {passed:false, detail:String(error)}); }
})();

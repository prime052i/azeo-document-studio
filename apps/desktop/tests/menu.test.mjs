import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { available } from "../src/workspace.ts";

const catalog = JSON.parse(readFileSync(new URL("../shared/menu.json", import.meta.url)));
const pdf = {id:"1", kind:"pdf", pages:3, page:1, signing:true, ocr_languages:["eng"],
  pdfDirty:true, canUndoPdf:true, canRedoPdf:true, export_profiles:["word-fixed","word-semantic","excel-us","excel-de","powerpoint"]};
const md = {id:"2", kind:"markdown", history:{canUndo:true,canRedo:true}};

test("every menu command has a supported context and a unique ID", () => {
  const ids = catalog.map(action => action.id);
  assert.equal(ids.length, new Set(ids).size);
  const tabs = [md,pdf,{...pdf,id:"3"}];
  assert.deepEqual(new Set([...available(tabs,md,false), ...available(tabs,pdf,false)]), new Set(ids));
});

test("commands follow the current document, installed capabilities and job state", () => {
  assert.deepEqual(new Set(available([],undefined,false)), new Set(["open","guide"]));
  assert.deepEqual(available([md],md,true), []);
  const book = {...pdf,viewer_only:true,page:0};
  const read = available([book],book,false);
  for (const id of ["find","goToPage","lastPage","outline"]) assert.ok(read.includes(id));
  for (const id of ["firstPage","save","print","rotate","word-fixed","ocr","sign"]) assert.ok(!read.includes(id));
  const limited = {...pdf,signing:false,ocr_languages:[],export_profiles:[]};
  const edit = available([limited,book],limited,false);
  for (const id of ["ocr","sign","verify","compare","merge","word-semantic"]) assert.ok(!edit.includes(id));
});

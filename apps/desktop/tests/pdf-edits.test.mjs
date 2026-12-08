import { test } from "node:test";
import assert from "node:assert/strict";
import { pageOrder } from "../src/pdfEdits.ts";

test("page sequences preserve explicit order and reject overlap and invalid boundaries", () => {
  assert.deepEqual(pageOrder(" 4 - 2, 1",4), [3,2,1,0]);
  for (const input of ["","1,","1-3,2","3-0","2.5","-1","5"]) assert.throws(() => pageOrder(input,4));
});

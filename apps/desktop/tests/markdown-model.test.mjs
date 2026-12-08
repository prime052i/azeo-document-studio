import { test } from "node:test";
import assert from "node:assert/strict";
import { parseMarkdown, replaceText, fromTextarea, MarkdownHistory } from "../src/markdownModel.ts";

const source = "# Alpha\r\n\r\n| First | Unit |\r\n| --- | --- |\r\n| **same** | same |\r\n\r\n$E=mc^2$\r\n\r\n![Diagram](assets/plot.png)\r\n\r\n<script>untouched</script>\r\n";
test("positioned AST edits preserve every byte outside the selected table cell", () => {
  const root = parseMarkdown(source);
  assert.deepEqual(root.children.map(node => node.type), ["heading","table","paragraph","paragraph","html"]);
  const cell = root.children[1].children[1].children[1].children[0];
  assert.equal(replaceText(source,root,cell,cell.value), source);
  const result = replaceText(source,root,cell," | β ** ");
  const start = cell.position.start.offset, end = cell.position.end.offset;
  assert.ok(result.startsWith(source.slice(0,start)));
  assert.ok(result.endsWith(source.slice(end)));
  assert.equal(parseMarkdown(result).children[1].children[1].children[1].children[0].value, " | β ** ");
  assert.throws(() => replaceText(source,root,cell,""), /structure/);
});
test("textarea edits and undo preserve original mixed line endings", () => {
  const before = "first\r\nsecond\nthird\r";
  const after = fromTextarea(before, "first\nsecond!\nthird\n");
  assert.equal(after, "first\r\nsecond!\nthird\r");
  const history = new MarkdownHistory();
  history.record(before, after);
  assert.equal(history.move(after, false), before);
  assert.equal(history.move(before, true), after);
  history.move(after,false);
  history.record(before, "changed");
  assert.equal(history.canRedo, false);
});

test("visual changes preserve the math and image AST and surrounding markup", async () => {
  const { replaceFormula, replaceImage } = await import("../src/markdownModel.ts");
  const root = parseMarkdown(source);
  const math = root.children[2].children[0], image = root.children[3].children[0];
  const changed = replaceFormula(source,root,math,"x^{2}");
  assert.equal(changed, source.replace("$E=mc^2$", "$x^{2}$"));
  const result = replaceImage(source,root,image,"Plot [A]", "assets/a b.png");
  assert.deepEqual(parseMarkdown(result).children[3].children.map(n => [n.alt,n.url]), [["Plot [A]", "assets/a b.png"]]);
  assert.ok(result.endsWith("\r\n\r\n<script>untouched</script>\r\n"));
});

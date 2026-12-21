import test from "node:test";
import assert from "node:assert/strict";
import { studies, analyze } from "./model.mjs";
const run = (i, retention = 80) => {
  const s = studies[i];
  return analyze(i, s.cost, s.value, s.margin, 25, retention);
};
test("PSA contribution and marginal return gate", () => {
  const r = run(0);
  assert.equal(r.profit, 48000);
  assert.equal(r.budget, 12000);
  assert.equal(Math.round(r.forecast), 5280);
  assert.equal(run(0, 50).budget, 0);
});
test("Ghost lift spans zero but even the high estimate loses money", () => {
  const r = run(1);
  assert.ok(r.radius > r.effect && r.high < 0);
  assert.equal(r.status, "Reallocate");
});
test("Matched markets use paired differences", () => {
  const r = run(2);
  assert.equal(Math.round(r.radius), 342);
  assert.equal(r.budget, 5625);
});
test("DiD uses only post-period excess and blocks expansion", () => {
  const r = run(3);
  assert.equal(r.effect, 500);
  assert.equal(r.low, null);
  assert.equal(r.budget, 0);
});

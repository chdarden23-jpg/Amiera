'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const gradients = [];
const context = {
  setTransform() {}, clearRect() {}, fillRect() {},
  createRadialGradient(x, y, start, x2, y2, end) {
    const gradient = {start, end, stops: [], addColorStop(offset, color) { this.stops.push([offset, color]); }};
    gradients.push(gradient);
    return gradient;
  }
};
const canvas = {getContext: () => context};
const stage = {
  dataset: {}, style: {setProperty() {}},
  getBoundingClientRect: () => ({left: 0, top: 0, width: 400, height: 500}),
  querySelector: () => ({querySelector: () => ({getBoundingClientRect: () => ({left: 150, top: 200, width: 100, height: 100})})}),
  querySelectorAll: () => []
};
const sandbox = {
  $: () => canvas, stage, root: {dataset: {bbView: 'session'}}, s: {expand: 0},
  window: {devicePixelRatio: 1, matchMedia: () => ({matches: true})},
  ResizeObserver: class { observe() {} }
};
const source = fs.readFileSync(require('node:path').join(__dirname, '../breathing_light_engine.js'), 'utf8');
vm.runInNewContext(source, sandbox);

for (const [visual, radius, startScale, firstColor, lastColor] of [
  ['golden_lotus', 49.2, (.28 + (.492 - .28) * .2) / .492, '173,94,232', '155,72,221'],
  ['rose_quartz_heart', 46.8, 1.07, '255,210,135', '255,187,83'],
  ['winged_heart', 40.4, 1.07, '255,252,247', '255,252,247'],
  ['aneira_herself', 49, 1.07, '255,208,130', '175,99,235'],
  ['purple_gold_shimmer', 50, 1.07, '255,208,130', '175,99,235']
]) {
  stage.dataset.visual = visual;
  vm.runInNewContext('resizeLight()', sandbox);
  for (const [signal, scale, alpha] of [[-1, startScale, .32], [0, startScale, .32], [1, 1.5, .52], [2, 1.5, .52]]) {
    gradients.length = 0;
    vm.runInNewContext(`paintBreathingLight(${signal})`, sandbox);
    assert.equal(gradients.length, 1, visual);
    const gradient = gradients[0];
    assert.ok(Math.abs(gradient.end / radius - scale) < 1e-10, visual);
    assert.equal(gradient.stops[2][1], `rgba(${firstColor},${alpha})`, visual);
    assert.equal(gradient.stops[5][1], `rgba(${lastColor},0)`, visual);
  }
}

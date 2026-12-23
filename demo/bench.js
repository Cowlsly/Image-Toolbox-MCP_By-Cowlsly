"use strict";
const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d", {willReadFrequently: true});
const fixture = document.querySelector("#fixture");
const surface = document.querySelector("#surface");
function draw() {
  ctx.clearRect(0, 0, 128, 128);
  if (fixture.value === "opaque") {
    ctx.fillStyle = "#f4efe8";
    ctx.fillRect(0, 0, 128, 128);
  }
  ctx.beginPath();
  ctx.moveTo(64, 9);
  ctx.lineTo(106, 64);
  ctx.lineTo(64, 119);
  ctx.lineTo(22, 64);
  ctx.closePath();
  if (fixture.value === "matte") {
    ctx.strokeStyle = "rgba(255,255,255,.5)";
    ctx.lineWidth = 8;
    ctx.stroke();
  }
  ctx.fillStyle = "#00a86b";
  ctx.fill();
  canvas.dataset.surface = surface.value;
  const pixels = ctx.getImageData(0, 0, 128, 128).data;
  let transparent = 0, partial = 0;
  for (let i = 3; i < pixels.length; i += 4) {
    if (pixels[i] === 0) transparent++;
    else if (pixels[i] < 255) partial++;
  }
  document.querySelector("output").textContent =
    `128 × 128 pixels · ${transparent} transparent · ${partial} partially transparent · ${16384-transparent-partial} opaque`;
}
fixture.addEventListener("change", draw);
surface.addEventListener("change", draw);
draw();

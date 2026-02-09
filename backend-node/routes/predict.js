const express = require("express");
const path = require("path");
const router = express.Router();
const { spawn } = require("child_process");

const predictScript = path.join(__dirname, "..", "..", "python", "predict.py");

router.post("/", (req, res) => {
  const { nippos } = req.body;

  if (!nippos) {
    return res.status(400).json({ error: "nippos wajib diisi" });
  }

  const py = spawn("python3", [
    predictScript,
    nippos
  ]);

  let output = "";
  let errOutput = "";
  py.stdout.on("data", data => output += data.toString());
  py.stderr.on("data", data => errOutput += data.toString());

  py.on("close", (code) => {
    try {
      res.json(JSON.parse(output));
    } catch {
      const message = [output, errOutput].filter(Boolean).join(" ").trim()
        || `Skrip Python gagal (exit code: ${code})`;
      console.error("Predict error:", message);
      res.status(500).json({ error: message });
    }
  });
});

module.exports = router;

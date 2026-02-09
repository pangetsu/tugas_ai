const express = require("express");
const bodyParser = require("body-parser");
const predictRoute = require("./routes/predict");

const app = express();
app.use(bodyParser.json());

app.use("/predict", predictRoute);

app.listen(3000, () => {
  console.log("REST API running at http://localhost:3000");
});


// # TRAIN MODEL
// python3 train_model.py

// # RUN API
// node backend-node/app.js
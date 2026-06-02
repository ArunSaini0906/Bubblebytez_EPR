const fs = require("fs");
const path = require("path");
const { chromium } = require("../app/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const htmlPath = path.join(root, "presentation_output", "presentation_preview.html");
const pdfPath = path.join(root, "presentation_output", "Education_ERP_Project_Presentation.pdf");

(async () => {
  const chromePath = [
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  ].find((candidate) => fs.existsSync(candidate));
  const browser = await chromium.launch(chromePath ? { executablePath: chromePath } : {});
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  await page.goto(`file:///${htmlPath.replace(/\\/g, "/")}`, { waitUntil: "load" });
  await page.pdf({
    path: pdfPath,
    width: "13.333333in",
    height: "7.5in",
    printBackground: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
    preferCSSPageSize: true,
  });
  await browser.close();
  console.log(pdfPath);
})();

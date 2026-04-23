// docgen.config.js
const path = require("path");

module.exports = {
  // Where your Vue components live
  componentsRoot: "src",

  // Which files to parse
  components: "**/components/**/*.vue",

  // Where to output the generated Markdown files
  // Note: Make sure this relative path is correct from the location of this config file!
  outDir: "../apidocs/components",

  getDestFile: (file, config) => {
    // 1. Get the path of the component relative to the componentsRoot ('src')
    // e.g., "components/Button.vue"
    const relativePath = path.relative(config.componentsRoot, file);

    // 2. Parse the path to separate the folder structure from the filename
    const parsedPath = path.parse(relativePath);

    // 3. Join the outDir, the internal folder structure, and the new .md filename
    return path.join(config.outDir, parsedPath.dir, `${parsedPath.name}.md`);
  },
};

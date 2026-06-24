// Target the specific component template file and extract its default export
const defaultComponentTemplate =
  require("vue-docgen-cli/lib/templates/component").default ||
  require("vue-docgen-cli/lib/templates/component");

module.exports = {
  // Specify Vue components location
  components: "src/components/**/*.{vue,ts,js}",

  // Target directory for the documentation
  outDir: "../apidocs/webapp_docs",

  // Ignore specific files or directories
  ignore: ["**/node_modules/**", "**/tests/**", "**/*.md"],

  // Single file name (Relative to outDir)
  outFile: "components.md",

  // Prevent automatic README.md appending
  getDocFileName: () => false,

  // Add custom template logic
  templates: {
    component: (renderedUsage, doc, config, fileName, requiresMd, options) => {
      // Check if the parsed component has any actual documentation data
      const hasDocs =
        (doc.props && doc.props.length > 0) ||
        (doc.events && doc.events.length > 0) ||
        (doc.methods && doc.methods.length > 0) ||
        (doc.slots && doc.slots.length > 0) ||
        doc.description ||
        (doc.tags && Object.keys(doc.tags).length > 0);

      // If it is completely empty, return an empty string to skip it entirely
      if (!hasDocs) {
        return "";
      }

      // Otherwise, pass the data back to the default component template renderer
      return defaultComponentTemplate(renderedUsage, doc, config, fileName, requiresMd, options);
    },
  },
};

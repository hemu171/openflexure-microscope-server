# Component & Script Documentation Guide

Consistent documentation ensures our codebase remains maintainable and our automated tools (like `vue-docgen` and `jsdoc2md`) can generate accurate API references. Below are the standard templates and placement rules for documenting both Vue UI components and plain JavaScript files.

## Vue Components (Options API)

When documenting `.vue` files, `vue-docgen` reads the Abstract Syntax Tree (AST) of our code. This means **where** you place your comments is just as important as what you write.

By default, the generated Markdown files for Vue components will only contain documentation for the following: Component Descriptions, Props, Events, Slots, and Methods (only if explicitly marked public).

### Copy-Paste Template: Vue Component

```html
<template>
  <div class="custom-card">
    <slot name="header"></slot>
  </div>
</template>

<script>
/**
 * The main container component for displaying interactive data cards.
 * This description will appear at the very top of the generated Markdown.
 * * @displayName Interactive Data Card
 */
export default {
  name: 'InteractiveCard',
  
  props: {
    /**
     * The unique identifier for the card's data node.
     * Note: type, required, and default are inferred automatically.
     */
    nodeId: {
      type: String,
      required: true
    }
  },

  methods: {
    /**
     * Triggers a manual refresh of the card data.
     * You MUST include the `@public` tag, or vue-docgen will ignore this method.
     * * @public
     */
    refreshData() {
      // Logic here...

      /**
       * Fired when the data refresh successfully completes.
       * The comment must sit directly above the $emit call.
       * * @event data-refreshed
       * @type {object} 
       * @property {number} timestamp - The exact time of completion
       */
      this.$emit('data-refreshed', { timestamp: Date.now() });
    }
  }
}
</script>

```

---

## Plain JavaScript Files (Helpers, Stores)

We maintain strict JSDoc for pure JavaScript files (`src/helpers`, `src/stores`, etc.). This ensures IDE IntelliSense works flawlessly and our logic layer is properly documented by `jsdoc2md`.

### Copy-Paste Template: JS Functions

For standard functions, place the comment block directly above the `export` or function declaration. Be sure to document all parameters and return types.

```javascript
/**
 * Example of how to document JS files like stores, tests, helpers, and configurations.
 * Formats a raw date string into a localized human-readable format.
 * * @param {string} dateString - The raw ISO date string from the API
 * @param {boolean} [includeTime=false] - Whether to include hours and minutes
 * @returns {string} The localized date string (e.g., "Jan 1, 2026")
 */
export function formatDate(dateString, includeTime = false) {
  // function logic...
}

```

### Copy-Paste Template: JS Objects & Constants

For configuration objects or state mappings, explicitly define the type as `Object` and map out the internal properties so other developers know exactly what the object contains without having to console log it.

```javascript
/**
 * Example of how to document exported objects and constants.
 * Contains global networking configurations for the application.
 * * @type {Object}
 * @property {string} baseUri - The root URL for all requests
 * @property {number} timeout - Request timeout in milliseconds
 */
export const apiConfig = {
  baseUri: 'https://microscope.local',
  timeout: 5000
};

```
# Vue & JS Documentation Standard

Welcome to the project documentation guide. We use vue-docgen combined with an automated cleanup script that reads our source code, builds comprehensive Markdown files, and generates a centralised index for our component library.

To keep our documentation clean, accurate, and free of empty files or `<anonymous1>` payloads, please follow the guidelines and use the copy-paste templates below.

## Vue Components (Options API)

Our automated script focuses strictly on documenting the Public API of a component.

What gets documented: Props, Events, Slots, and Exposed Methods.
What gets ignored: Internal state (data, computed, watchers) and internal methods.

### Copy-Paste Template: VUE Component

Use this as a reference for a fully documented Vue component.

```HTML
<template>
  <div class="my-component">
    <slot name="header"></slot>
    <button @click="handleClick">{{ title }}</button>
    <slot></slot>
  </div>
</template>

<script>
/**
 * This is just an example of a documented component
 * A reusable card component with an interactive header button.
 * Use this to wrap standard dashboard widgets.
 */
export default {
  name: 'MyComponent',
  
  props: {
    /** * The text displayed inside the primary button. 
     */
    title: {
      type: String,
      required: true
    },
    /** * Applies the dark theme styling if true. 
     */
    isDark: {
      type: Boolean,
      default: false
    }
  },

  emits: {
    /**
     * Just and example of how to document an emit.
     * @param {Object} payload - The event data
     * @param {number} payload.timestamp - When the click occurred
     */
    actionClicked: (payload) => true
  },

  data() {
    return {
      clickCount: 0 // Internal state is ignored by the doc generator
    }
  },

  methods: {
    /**
     * Resets the click counter back to zero.
     * @public
     */
    resetCounter() {
      this.clickCount = 0;
    },
    
    // Internal methods do NOT get a JSDoc block or @public tag.
    // The script will safely ignore them.
    handleClick(event) {
      this.clickCount++;
      this.$emit('actionClicked', { timestamp: Date.now() });
    }
  }
}
</script>
```

### Tips for Vue Components


* Top-Level Description: Always put a ``/** ... */`` block right above ``export default {...}`` (or defineComponent).

```JavaScript
/**
 * Displays a condensed, read-only summary of a user's profile.
 * Used primarily in the sidebar and search results list.
 * * @example
 * <UserProfileCard :user-data="selectedUser" @click="openModal" />
 */
export default defineComponent({
  name: "microscopeComponent",
  // ... props and setup ...
});
```

* Props: Just put a ``/** description */`` above the prop name. The script automatically extracts the Type, Required status, and Default value based on your JS code.

```JavaScript
props: {
  /**
   * Just an example of how to document a prop.
   */
  nameThing: {
    type: String,
    required: true,
    default: "thingy" 
  }
}
```

* Events showing ``<anonymous1>`` types: To prevent the parser from showing this tag, you MUST document your emits object with ``@param`` tags (as shown in the template).

```JavaScript
export default {
  emits: {
    /**
     * Just an example of function description
     * @param {Object} microscopeData - Just an example of data payload.
     */
    'some-function-updated': (microscopeData) => {
      // Optional: You can put runtime validation logic here, 
      // or just return true to bypass validation.
      return true; 
    }
  }
}
```

* Slots: Document slots using HTML comments (`<!-- -->`) inside the ``<template>`` block, placed directly above the actual ``<slot>`` tag.

```HTML
<template>
  <div class="some class">
    <!-- Slot for the main title text of the card -->
    <slot name="header"></slot>
  </div>
</template>
```

* Methods: Only add JSDoc comments containing the ``@public`` tag to methods you want to expose. Leave internal methods uncommented so they remain hidden from the public documentation.

```JavaScript
class someMicroscopeFunction {
  /**
   * Just and example to copy paste
   * @public
   * @param {Object} someThing - Adds a thing.
   */
  addItem(item) {
    this.items.push(item);
    this._updateStore(); // This is an internal method
  }

  // No JSDoc here! This is hidden from public documentation.
  // This is a internal method.
  // Other developers shouldn't call this directly; it's just a helper for the class.
  _recalculateTotal() {
    this.total = this.items.reduce((sum, item) => sum + item.price, 0);
  }
}
```

## Plain JavaScript Files (Helpers, Stores)

While vue-docgen is explicitly designed for our UI components, we still maintain strict JSDoc standards for pure JavaScript files (src/helpers, src/stores, etc.) for IDE IntelliSense and logic layer documentation.

### Copy-Paste Template: JS Functions

```JavaScript

/**
 * Just and example of how to document JS files like store, test, helpers and configurations
 * Formats a raw date string into a localised human-readable format.
 * @param {string} dateString - The raw ISO date string from the API
 * @param {boolean} [includeTime=false] - Whether to include hours and minutes
 * @returns {string} The localised date string (e.g., "Jan 1, 2026")
 */
export function formatDate(dateString, includeTime = false) {
  // function logic...
}
```

### Copy-Paste Template: JS Objects/Constants


```JavaScript
/**
 * Just another example for copy paste for documentation
 * @type {Object}
 * @property {string} baseUri - The root URL for all requests
 * @property {number} timeout - Request timeout in milliseconds
 */
export const apiConfig = {
  baseUri: 'https://microscope.local',
  timeout: 5000
};
```

## Resolving the Uncovered Report

When you run the documentation generator, the post-build script cleans up empty files and creates a file called _Uncovered_Report.md. This acts as our team's Technical Debt To-Do List.

- [Report](./_Uncovered_Report#uncovered-files)

If a component appears on this list, it means the script determined it lacked a documented Public API. It was deleted from the generated docs because it did not contain at least one of the following:

* Documented Props
* Documented Events (emits)
* Documented Slots
* Documented Methods (with @public)

### How to fix a flagged file: 

* If it's a reusable component: Open the source file and ensure you have properly commented its props, events, slots, or public methods using the templates above. Re-run the generator, and it will be promoted to the main index.md page!

* If it's a View or Layout wrapper: Views often don't have a distinct Public API because they are bound to a router rather than imported by other components. If a file on the list is just a View, you can safely ignore it.
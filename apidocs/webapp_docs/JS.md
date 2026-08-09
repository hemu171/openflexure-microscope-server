# JavaScript API Reference

*This document contains the API reference for the application's JavaScript modules.*

---

<a name="module_docgen-config"></a>

## docgen-config

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 1)
<br>
> **Meta:** `module`
<br>
Configuration file for vue-docgen-cli.
Defines the components to parse, output location, ignore rules,
and custom template rendering logic to filter out undocumented components.

<div class="api-nested" style="margin-left:1.25em; border-left:2px solid rgba(128,128,128,0.35); padding-left:1em;">

<a name="module_docgen-config.components"></a>

### components

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 23)
<br>
> **Meta:** `member` | `static`
<br>
Specify Vue components location using a glob pattern.

<a name="module_docgen-config.outDir"></a>

### outDir

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 29)
<br>
> **Meta:** `member` | `static`
<br>
Target directory for the generated documentation.

<a name="module_docgen-config.ignore"></a>

### ignore

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 35)
<br>
> **Meta:** `member` | `static`
<br>
List of glob patterns for files or directories to ignore during parsing.

<a name="module_docgen-config.outFile"></a>

### outFile

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 41)
<br>
> **Meta:** `member` | `static`
<br>
Output all component documentation into a single file (Relative to outDir).

<a name="module_docgen-config.templates"></a>

### templates

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 55)
<br>
> **Meta:** `member` | `static`
<br>
Custom template functions to override default vue-docgen-cli rendering logic.

<div class="api-nested" style="margin-left:1.25em; border-left:2px solid rgba(128,128,128,0.35); padding-left:1em;">

<a name="module_docgen-config.templates.component"></a>

#### component(renderedUsage, doc, config, fileName, requiresMd, options)

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 69)
<br>
> **Meta:** `function` | `static`
<br>
Custom component template renderer.
Filters out components that do not contain any documentation data
(props, events, methods, slots, description, or tags).

**Returns**: <code>string</code> - The rendered markdown string for the component, or an empty string if skipped.  

| Param | Type | Description |
| --- | --- | --- |
| renderedUsage | <code>Object</code> | The rendered usage examples. |
| doc | <code>Object</code> | The parsed component documentation data object. |
| config | <code>Object</code> | The current vue-docgen configuration object. |
| fileName | <code>string</code> | The name/path of the parsed component file. |
| requiresMd | <code>Array.&lt;Object&gt;</code> | Array of required markdown files associated with the component. |
| options | <code>Object</code> | Additional rendering options. |

</div>

<a name="module_docgen-config.getDocFileName"></a>

### getDocFileName()

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/docgen.config.js` (Line 49)
<br>
> **Meta:** `function` | `static`
<br>
Function to determine the output file name for component docs.
Returning false prevents automatic README.md appending, enforcing the single outFile.

**Returns**: <code>boolean</code> \| <code>string</code> - Returns false to disable separate doc files.  
</div>

<a name="module_settings"></a>

## settings

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/stores/settings.js` (Line 1)
<br>
> **Meta:** `module`
<br>
Settings and state related to the microscope connection.

<div class="api-nested" style="margin-left:1.25em; border-left:2px solid rgba(128,128,128,0.35); padding-left:1em;">

<a name="module_settings.useSettingsStore"></a>

### useSettingsStore

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/stores/settings.js` (Line 26)
<br>
> **Meta:** `constant` | `static`
<br>
A Pinia store for managing application settings and state related to the microscope connection.
This store includes state variables for connection status, error messages, active streams,
and user preferences such as theme and navigation settings. It also provides actions to
reset the state, set the connection status, and manage active streams.

<a name="module_settings..getOriginFromLocation"></a>

### getOriginFromLocation()

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/stores/settings.js` (Line 13)
<br>
> **Meta:** `function` | `inner`
<br>
Get the origin from the current window location.

**Returns**: <code>string</code> - The origin URL (e.g., "http://microscope.local:5000/api/v3").  
</div>

<a name="module_setup"></a>

## setup

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/tests/unit/setup.js` (Line 1)
<br>
> **Meta:** `module`
<br>
<div class="api-nested" style="margin-left:1.25em; border-left:2px solid rgba(128,128,128,0.35); padding-left:1em;">

<a name="module_setup..consoleWarnWatchdog"></a>

### consoleWarnWatchdog

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/tests/unit/setup.js` (Line 16)
<br>
> **Meta:** `member` | `inner`
<br>
This file sets up the testing environment for all unit tests, including:
- Mocking localStorage to prevent side effects and ensure test isolation.
- Spying on console.warn and console.error to catch any Vue warnings or uncaught exceptions during component mounting.
- Cleaning up the DOM and memory after each test to prevent leaks and ensure a fresh state for subsequent tests.
- Enforcing strict failure on any Vue warnings or console errors to maintain high code quality and catch issues early.

**File:**: Global setup for unit tests.  
</div>

<a name="componentModules"></a>

## componentModules

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/tests/unit/allComponents.spec.js` (Line 28)
<br>
> **Meta:** `constant` | `global`
<br>
Vite eagerly grabs all .vue components, explicitly excluding the experimental folder.

<a name="skipList"></a>

## skipList

> **Source:** `/builds/openflexure/openflexure-microscope-server/webapp/src/tests/unit/allComponents.spec.js` (Line 36)
<br>
> **Meta:** `constant` | `global`
<br>
**Note**: IMPORTANT: Skip list, add here components that have their own test .spec.js file  

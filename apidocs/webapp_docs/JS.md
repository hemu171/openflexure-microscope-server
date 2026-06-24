## Modules

* [settings](#module_settings)
    * _static_
        * [.useSettingsStore](#module_settings.useSettingsStore)
    * _inner_
        * [~getOriginFromLocation()](#module_settings..getOriginFromLocation) ⇒ <code>string</code>

## Members

<dl>
<dt><a href="#consoleWarnWatchdog">consoleWarnWatchdog</a></dt>
<dd><p>This file sets up the testing environment for all unit tests, including:</p>
<ul>
<li>Mocking localStorage to prevent side effects and ensure test isolation.</li>
<li>Spying on console.warn and console.error to catch any Vue warnings or uncaught exceptions during component mounting.</li>
<li>Cleaning up the DOM and memory after each test to prevent leaks and ensure a fresh state for subsequent tests.</li>
<li>Enforcing strict failure on any Vue warnings or console errors to maintain high code quality and catch issues early.</li>
</ul>
</dd>
</dl>

## Constants

<dl>
<dt><a href="#componentModules">componentModules</a> : <code>Record.&lt;string, {default: any}&gt;</code></dt>
<dd><p>Vite eagerly grabs all .vue components, explicitly excluding the experimental folder.</p>
</dd>
<dt><a href="#skipList">skipList</a></dt>
<dd></dd>
<dt><a href="#localStorageMock">localStorageMock</a></dt>
<dd><p>Mock implementation of localStorage for testing purposes.</p>
</dd>
</dl>

## settings

> 📂 **Source:** `settings.js` (Line 1)
Settings and state related to the microscope connection.


* [settings](#module_settings)
    * _static_
        * [.useSettingsStore](#module_settings.useSettingsStore)
    * _inner_
        * [~getOriginFromLocation()](#module_settings..getOriginFromLocation) ⇒ <code>string</code>


* * *

### settings.useSettingsStore

> 📂 **Source:** `settings.js` (Line 27)
A Pinia store for managing application settings and state related to the microscope connection.
This store includes state variables for connection status, error messages, active streams,
and user preferences such as theme and navigation settings. It also provides actions to
reset the state, set the connection status, and manage active streams.

**Kind**: static constant of [<code>settings</code>](#module_settings)  

* * *

### settings~getOriginFromLocation() ⇒ <code>string</code>

> 📂 **Source:** `settings.js` (Line 13)
Get the origin from the current window location.

**Kind**: inner method of [<code>settings</code>](#module_settings)  
**Returns**: <code>string</code> - The origin URL (e.g., "http://microscope.local:5000/api/v3").  

* * *

## consoleWarnWatchdog

> 📂 **Source:** `setup.js` (Line 12)
This file sets up the testing environment for all unit tests, including:
- Mocking localStorage to prevent side effects and ensure test isolation.
- Spying on console.warn and console.error to catch any Vue warnings or uncaught exceptions during component mounting.
- Cleaning up the DOM and memory after each test to prevent leaks and ensure a fresh state for subsequent tests.
- Enforcing strict failure on any Vue warnings or console errors to maintain high code quality and catch issues early.

**Kind**: global variable  
**File:**: Global setup for unit tests.  

* * *

## componentModules : <code>Record.&lt;string, {default: any}&gt;</code>

> 📂 **Source:** `allComponents.spec.js` (Line 28)
Vite eagerly grabs all .vue components, explicitly excluding the experimental folder.

**Kind**: global constant  

* * *

## skipList

> 📂 **Source:** `allComponents.spec.js` (Line 36)
**Kind**: global constant  
**Note**: IMPORTANT: Skip list, add here components that have their own test .spec.js file  

* * *

## localStorageMock

> 📂 **Source:** `setup.js` (Line 18)
Mock implementation of localStorage for testing purposes.

**Kind**: global constant  

* * *


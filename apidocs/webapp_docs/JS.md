## Modules

* [settings](#module_settings)
    * _static_
        * [.useSettingsStore](#module_settings.useSettingsStore)
    * _inner_
        * [~getOriginFromLocation()](#module_settings..getOriginFromLocation) ⇒ <code>string</code>
* [setup](#module_setup)
    * [~consoleWarnWatchdog](#module_setup..consoleWarnWatchdog)
    * [~localStorageMock](#module_setup..localStorageMock)

## Constants

<dl>
<dt><a href="#componentModules">componentModules</a> : <code>Record.&lt;string, {default: any}&gt;</code></dt>
<dd><p>Vite eagerly grabs all .vue components, explicitly excluding the experimental folder.</p>
</dd>
<dt><a href="#skipList">skipList</a></dt>
<dd></dd>
</dl>

<a name="module_settings"></a>

## settings
Settings and state related to the microscope connection.


* [settings](#module_settings)
    * _static_
        * [.useSettingsStore](#module_settings.useSettingsStore)
    * _inner_
        * [~getOriginFromLocation()](#module_settings..getOriginFromLocation) ⇒ <code>string</code>


* * *

<a name="module_settings.useSettingsStore"></a>

### settings.useSettingsStore
A Pinia store for managing application settings and state related to the microscope connection.
This store includes state variables for connection status, error messages, active streams,
and user preferences such as theme and navigation settings. It also provides actions to
reset the state, set the connection status, and manage active streams.

**Kind**: static constant of [<code>settings</code>](#module_settings)  

* * *

<a name="module_settings..getOriginFromLocation"></a>

### settings~getOriginFromLocation() ⇒ <code>string</code>
Get the origin from the current window location.

**Kind**: inner method of [<code>settings</code>](#module_settings)  
**Returns**: <code>string</code> - The origin URL (e.g., "http://microscope.local:5000/api/v3").  

* * *

<a name="module_setup"></a>

## setup

* [setup](#module_setup)
    * [~consoleWarnWatchdog](#module_setup..consoleWarnWatchdog)
    * [~localStorageMock](#module_setup..localStorageMock)


* * *

<a name="module_setup..consoleWarnWatchdog"></a>

### setup~consoleWarnWatchdog
This file sets up the testing environment for all unit tests, including:
- Mocking localStorage to prevent side effects and ensure test isolation.
- Spying on console.warn and console.error to catch any Vue warnings or uncaught exceptions during component mounting.
- Cleaning up the DOM and memory after each test to prevent leaks and ensure a fresh state for subsequent tests.
- Enforcing strict failure on any Vue warnings or console errors to maintain high code quality and catch issues early.

**Kind**: inner property of [<code>setup</code>](#module_setup)  
**File:**: Global setup for unit tests.  

* * *

<a name="module_setup..localStorageMock"></a>

### setup~localStorageMock
Mock implementation of localStorage for testing purposes.

**Kind**: inner constant of [<code>setup</code>](#module_setup)  

* * *

<a name="componentModules"></a>

## componentModules : <code>Record.&lt;string, {default: any}&gt;</code>
Vite eagerly grabs all .vue components, explicitly excluding the experimental folder.

**Kind**: global constant  

* * *

<a name="skipList"></a>

## skipList
**Kind**: global constant  
**Note**: IMPORTANT: Skip list, add here components that have their own test .spec.js file  

* * *



<a name="consoleWarnWatchdog"></a>

## consoleWarnWatchdog
This file sets up the testing environment for all unit tests, including:
- Mocking localStorage to prevent side effects and ensure test isolation.
- Spying on console.warn and console.error to catch any Vue warnings or uncaught exceptions during component mounting.
- Cleaning up the DOM and memory after each test to prevent leaks and ensure a fresh state for subsequent tests.
- Enforcing strict failure on any Vue warnings or console errors to maintain high code quality and catch issues early.

**Kind**: global variable  
**File:**: Global setup for unit tests.  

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

<a name="localStorageMock"></a>

## localStorageMock
Mock implementation of localStorage for testing purposes.

**Kind**: global constant  

* * *


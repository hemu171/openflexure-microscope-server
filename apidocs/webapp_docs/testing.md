# Testing Documentation

## Specific testing methodology
The testing architecture for the OpenFlexure Microscope Server UI implements a multi-tier validation strategy. The methodology utilizes Vitest to execute fast, isolated unit and component tests. Playwright is deployed to manage browser-based integration testing and validate sequential user interactions. The execution environment strictly enforces memory safety, isolates processes to prevent cross-DOM pollution, and forces immediate pipeline failures upon detecting Vue warnings or console errors.

## Vitest configurations
The `vitest.config.mjs` file dictates the unit testing environment parameters. The configuration mandates `happy-dom` for memory-efficient simulation of the Document Object Model. To maintain stability in Continuous Integration pipelines, test execution is restricted to a single thread within a `forks` pool. Code coverage analysis relies on the `v8` provider and enforces strict baseline thresholds: 4% for lines, 3% for statements, 2% for functions, and 1% for branches. The Vue compiler is instructed to set `hoistStatic` to `false`, rendering all HTML dynamically to suppress missing reference warnings. Large dependencies, including `uikit`, `openseadragon`, and `material-symbols`, are pre-bundled in the Vite optimizer to minimize recurrent parsing and memory overhead. Local module aliases ensure the testing suite prioritizes local package installations over global ones.

*   Reference: [Vitest Configuration Documentation](https://vitest.dev/config/)

## Passing Mocks for props, store and mixins
Test-specific properties and initial state injections are managed via a `componentOverrides` dictionary imported from `overrides.js`. Pinia state management stores are mocked using the `@pinia/testing` library, where `createTestingPinia` injects the predefined initial state. Global mixin methods, such as `readThingProperty`, `thingActionAvailable`, and `thingDescription`, are stubbed directly within the `global.mocks` configuration of the `shallowMount` function to minimize repetitive test boilerplate. Prior to component mounting, the test runner executes `vi.useFakeTimers()` and `vi.resetAllMocks()` to ensure a pristine execution state.

*   Reference: [Pinia Testing Documentation](https://pinia.vuejs.org/core-concepts/testing.html)
*   Reference: [Vue Test Utils Global Mocks](https://test-utils.vuejs.org/guide/advanced/vue-router.html#mocking-global-properties)

## Testing level 1: stores test

### Execution Methodology

Execute state management testing utilizing Vitest to validate Pinia store logic. Enforce isolated execution environments by injecting a fresh Pinia instance via `setActivePinia(createPinia())` within the `beforeEach` test hook.

### Mocking Requirements

Stub global browser properties utilizing `vi.stubGlobal` prior to store initialization to prevent execution crashes during computed property evaluation. Intercept network protocol operations utilizing `vi.mock("axios")`. Execute `vi.clearAllMocks()` between test blocks to purge execution history.

### Validation Parameters

* **Initialization:** Verify expected default values for standard state variables, evaluating boolean flags, numeric maps, and strings. Assert successful parsing of computed properties calculated from mocked global parameters.


* **Synchronous Actions:** Assert state mutations execute as specified when triggering synchronous store methods, including updating connection flags and mutating dictionary definitions. Validate dictionary manipulation methods alter target state sizes and keys accurately.


* **Network Actions:** Inject simulated HTTP payloads by resolving mocked Axios calls to validate store handling of fetched external configurations. Verify string manipulation logic extracts correct identifiers from provided URIs. Assert rejection handling intercepts failed HTTP status codes appropriately.


* **Parsing and Logic Operations:** Test standalone utility functions independently to validate fault tolerance against undefined parameters, variable input types, and mismatched operation requests. Validate URL string generation resolves accurately, enforcing logic rules for relative URL concatenation, absolute URL overrides, and redundant slash normalization. Assert nested property evaluators correctly identify nested objects or explicitly throw errors when targeted categories, properties, or operation forms are missing.


* Reference: [Pinia Testing Documentation](https://pinia.vuejs.org/cookbook/testing.html)
* Reference: [Vitest Mocking Documentation](https://vitest.dev/guide/mocking.html)

## Testing level 2: quick unit isolated mount (smoke-test)
The automated smoke testing suite, detailed in `allComponents.spec.js`, acts as the primary defense mechanism against fatal DOM runtime errors, missing dependencies, and memory leaks prior to production deployment. The testing script dynamically imports all Vue components using `import.meta.glob`, explicitly excluding the `experimental` directory and manually specified files listed in the `skipList`. A `shallowMount` operation executes sequentially on each resolved component. Post-execution, the environment aggressively resets by cleaning the virtual DOM, unmounting the wrapper, clearing timers, and triggering V8 garbage collection via `global.gc()` to eliminate memory leaks and cross-DOM pollution. The test suite fails immediately if dynamic imports yield invalid component paths or lack meta content.

*   Reference: [Vite Glob Import](https://vitejs.dev/guide/features.html#glob-import)
*   Reference: [Vue Test Utils shallowMount](https://test-utils.vuejs.org/api/#shallowmount)


## Testing level 3: sequential interactions
Sequential end-to-end integration tests are executed using Playwright, targeting the Chromium browser environment as defined in `playwright.config.js`. Test routines, such as those in `loggingContent.browser.js`, validate complex user flows by navigating application URLs, interacting with DOM elements via ARIA roles (`getByRole`), modifying combobox selections, and comparing the resulting UI state against predefined snapshots (`toMatchAriaSnapshot`). The configuration instructs Playwright to capture screenshots automatically upon test failure. The underlying test files are constructed utilizing Playwright Codegen to guarantee accurate targeting of ARIA roles.

Chromium is chosen based on the stability and relationship to [OpenFlexure Connect development.](https://openflexure.org/software/openflexure-connect)

*   Reference: [Playwright Codegen Documentation](https://playwright.dev/docs/codegen)
*   Reference: [Playwright Snapshot Testing](https://playwright.dev/docs/test-snapshots)

## Solving test warnings and failures
Code quality standards are enforced by a watchdog mechanism defined in `setup.js` that intercepts system outputs. During the `beforeEach` setup phase, `vi.spyOn` attaches to `console.warn` and `console.error`. Intercepted outputs are filtered for `[Vue warn]` tags and uncaught exceptions. Upon detection, the test runner is forced to fail by throwing raw string messages instead of standard `Error` objects. This technique bypasses Vitest stack trace generation, explicitly surfacing the offending code snippet in the console output. To prevent cross-test state pollution, local storage is overridden with a stubbed `localStorageMock` and cleared between executions.

## CI optimisations
The `package.json` command scripts heavily optimize test execution for Continuous Integration environments. The `test:unit` command implements `NODE_OPTIONS=--expose-gc` and `--logHeapUsage` to unlock V8's garbage collector for aggressive RAM clearance. The arguments `--pool=forks` and `--isolate=true` isolate executions by booting dedicated Node.js child processes for each file. The `--detectAsyncLeaks` flag identifies hanging intervals or unresolved API promises. Vite caching is explicitly bypassed using `--no-cache` to ensure a clean execution state. Playwright integration tests restrict parallel execution (`workers: 1`) when `process.env.CI` evaluates to true, preventing server overload and reducing test flakiness. The Playwright configuration also enables `forbidOnly: true` in CI environments to fail builds containing `.only` test modifiers.

*   Reference: [Vitest CLI Options](https://vitest.dev/guide/cli.html)

## Notes on development and goals

This test suite establishes the foundation for Vue web application testing. The objective is to secure a testing baseline and incrementally increase coverage during the maintenance cycle. Review the v8 output and coverage reports in the CI pipeline to monitor test coverage.

API hardening and destructive testing protocols are currently pending implementation. Strict type validation remains incomplete. While the foundational infrastructure supports .ts extensions and typescript-eslint, comprehensive TypeScript adoption is not considered for the current ground development.

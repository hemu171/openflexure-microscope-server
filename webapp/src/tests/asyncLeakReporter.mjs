/**
 * Custom ViTest reporter to error tests if async leaks found.
 *
 * This doesn't do anything if not detecting async leaks.
 */

export default class AsyncLeakReporter {
  onInit(vitest) {
    this.vitest = vitest;
  }

  onTestRunEnd() {
    const leaks = this.vitest?._state?.leakSet;

    if (leaks?.size > 0) {
      console.error(`ERROR: ${leaks?.size} async leak(s) detected`);
      process.exitCode = 1;
    }
  }
}

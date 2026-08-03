import { useIntersectionObserver } from "@vueuse/core";
import { mapState, mapActions } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";

// Gives each mixed-in component instance a unique, stable source id.
let nextStageUnlockId = 0;

/**
 * Generic "stage unlock" mixin.
 *
 * Any component can use this mixin to
 * unlock the stage (enabling jogging, autofocus, and click-to-move)
 * while it is visible on screen. The stage re-locks automatically as
 * soon as the component becomes invisible or is unmounted - see
 * `stageLocked` in stores/settings.js, which is unlocked whenever at
 * least one source is currently registered.
 *
 * Requires the component to track its own visibility (e.g. it has
 * its own IntersectionObserver, like streamContent.vue):
 *   call `this.unlockStage()` / `this.lockStage()` directly whenever
 *   visibility changes, and `this.lockStage()` again in beforeUnmount.
 */
export default {
  computed: {
    ...mapState(useSettingsStore, ["stageLocked"]),
  },

  methods: {
    ...mapActions(useSettingsStore, {
      _registerStageUnlock: "unlockStage",
      _releaseStageUnlock: "lockStage",
    }),

    _stageUnlockId() {
      if (!this.__stageUnlockId) {
        this.__stageUnlockId = `stage-unlock-${nextStageUnlockId++}`;
      }
      return this.__stageUnlockId;
    },

    // Register this component as unlocking the stage. Safe to call
    // repeatedly.
    unlockStage() {
      if (this._stageUnlockActive) return;
      this._stageUnlockActive = true;
      this._registerStageUnlock(this._stageUnlockId());
    },

    // Deregister this component. Safe to call repeatedly / speculatively
    // (e.g. unconditionally on unmount).
    lockStage() {
      if (!this._stageUnlockActive) return;
      this._stageUnlockActive = false;
      this._releaseStageUnlock(this._stageUnlockId());
    },
  },
};

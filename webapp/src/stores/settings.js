import { defineStore } from "pinia";
import { ref, computed } from "vue";

function getOriginFromLocation() {
  // This will default to the same origin that's serving
  // the web app.
  let url = new URL(window.location.href);
  return `${url.origin}/api/v3`;
}

// Define Pinia store
export const useSettingsStore = defineStore(
  "settings",
  () => {
    // State
    const baseUri = ref(getOriginFromLocation());
    const ready = ref(false);
    const waiting = ref(false);
    const error = ref("");
    const trackWindow = ref(true);
    const activeStreams = ref({});
    const microscopeHostname = ref("");

    // Set of arbitrary source ids currently "unlocking" the stage. Any
    // element can register itself as a source (see mixins/stageUnlockMixin.js)
    // - the stage is locked whenever no source is registered, and unlocked
    // as soon as at least one is. Jogging, autofocus, and click-to-move all
    // check `stageLocked` before acting.
    const stageUnlockSources = ref(new Set());
    const stageLocked = computed(() => stageUnlockSources.value.size === 0);

    // Persistent items:
    // The app theme (e.g. light/dark)
    const appTheme = ref("system");
    const disableStream = ref(false);
    // The origin to use if overriding with dev tools
    const overrideOrigin = ref("http://microscope.local:5000/api/v3");
    // The step sizes for navigation via control pane/keys presses
    const navigationStepSize = ref({
      x: 200,
      y: 200,
      z: 50,
    });
    // The axis inversion for navigation via control pane/keys presses
    const navigationInvert = ref({
      x: false,
      y: false,
      z: false,
    });

    // Actions
    function resetState() {
      waiting.value = false;
      ready.value = false;
      // On resetState there is no connection.
      error.value = "Microscope is not connected.";
    }

    function setConnected() {
      waiting.value = false;
      ready.value = true;
    }

    function addStream(id) {
      activeStreams.value[id] = true;
    }
    function removeStream(id) {
      activeStreams.value[id] = false;
    }

    // Register/deregister a "stage unlock" source by id. The stage stays
    // unlocked as long as at least one source is registered.
    function unlockStage(sourceId) {
      stageUnlockSources.value.add(sourceId);
    }
    function lockStage(sourceId) {
      stageUnlockSources.value.delete(sourceId);
    }

    // Export
    return {
      // State
      baseUri,
      ready,
      waiting,
      error,
      trackWindow,
      activeStreams,
      microscopeHostname,
      appTheme,
      disableStream,
      overrideOrigin,
      navigationStepSize,
      navigationInvert,
      stageLocked,

      // Actions
      resetState,
      setConnected,
      addStream,
      removeStream,
      unlockStage,
      lockStage,
    };
  },
  {
    // PiniaPluginPersistedState will now automatically persist ONLY these specific refs to localStorage
    persist: {
      pick: [
        "appTheme",
        "overrideOrigin",
        "disableStream",
        "navigationStepSize",
        "navigationInvert",
      ],
    },
  },
);

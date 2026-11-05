/**
 * @fileoverview
 * Global mixin providing access to the LabThings (WoT) API.
 *
 * This mixin is registered globally in `main.js` using. Do not
 * manually import it in components.
 */
import axios from "axios";
import { useWotStore } from "@/stores/wot.js";
import { useSettingsStore } from "@/stores/settings.js";
import { mapState, mapStores } from "pinia";

// Prevent task polling requests from hanging indefinitely.
const POLL_REQUEST_TIMEOUT_MS = 1000;

export default {
  data() {
    return {
      // Track browser-side task polling so it can be paused and resumed
      // without cancelling tasks running on the microscope.
      pollTimers: {},
      pollRequests: {},
    };
  },

  computed: {
    ...mapState(useSettingsStore, ["baseUri", "networkAvailable"]),
    ...mapStores(useWotStore),
  },

  methods: {
    thingDescription(thing) {
      return this.wotStore.thingDescriptions[thing];
    },
    thingList() {
      return this.wotStore.thingList;
    },
    thingAvailable(thing) {
      return this.wotStore.thingAvailable(thing);
    },
    thingPropertyUrl(thing, property, allowUndefined = false) {
      return this.wotStore.thingPropertyUrl(thing, property, "readproperty", allowUndefined);
    },
    thingActionUrl(thing, action, allowUndefined = false) {
      return this.wotStore.thingActionUrl(thing, action, "invokeaction", allowUndefined);
    },
    thingActionAvailable(thing, action) {
      return this.wotStore.thingAffordanceAvailable(thing, "actions", action);
    },
    thingPropertyAvailable(thing, property) {
      return this.wotStore.thingAffordanceAvailable(thing, "properties", property);
    },
    async readThingProperty(thing, property, silenceErrors = false) {
      const url = this.wotStore.thingPropertyUrl(thing, property, "readproperty", false);
      try {
        const response = await axios.get(url);
        return response.data;
      } catch (error) {
        // Connection failures must be detected even when ordinary errors
        // are silenced by the caller.
        if (this.isConnectionError(error)) {
          this.modalError(error);
        } else if (!silenceErrors) {
          this.modalError(error);
        }
        return undefined;
      }
    },
    async writeThingProperty(thing, property, value) {
      let url = this.wotStore.thingPropertyUrl(thing, property, "writeproperty", false);
      // `false` and 0 fail because axios turns it to ""
      // Other values should not be stringified or pydantic
      // can't parse them.
      if (value === false || value === true || value === 0) {
        value = JSON.stringify(value);
      }
      await axios.put(url, value, {
        headers: {
          "Content-Type": "application/json",
        },
      });
    },
    async invokeAction(thing, action, data, handleErrors = true) {
      let url = this.thingActionUrl(thing, action);
      try {
        let response = await axios.post(url, data);
        return response;
      } catch (error) {
        if (handleErrors) {
          this.modalError(error);
          return undefined;
        } else {
          throw error;
        }
      }
    },
    // Schedule the next browser-side status check for a running task.
    scheduleTaskPoll(taskUrl, delay) {
      if (!this.networkAvailable || !this.pollRequests[taskUrl]) return;

      clearTimeout(this.pollTimers[taskUrl]);

      this.pollTimers[taskUrl] = setTimeout(() => {
        delete this.pollTimers[taskUrl];

        if (!this.networkAvailable || !this.pollRequests[taskUrl]) return;

        const poll = this.pollRequests[taskUrl];

        this.pollUntilComplete(
          taskUrl,
          poll.ongoingMethod,
          poll.finalMethod,
          poll.interval,
          poll.modalErrors,
        );
      }, delay);
    },

    async pollUntilComplete(
      taskUrl,
      ongoingMethod,
      finalMethod,
      interval = 500,
      modalErrors = true,
    ) {
      this.pollRequests[taskUrl] = {
        ongoingMethod,
        finalMethod,
        interval,
        modalErrors,
      };

      if (!this.networkAvailable) {
        return;
      }

      try {
        const response = await axios.get(taskUrl, {
          timeout: POLL_REQUEST_TIMEOUT_MS,
        });

        if (!this.pollRequests[taskUrl]) {
          return;
        }

        const result = response.data.status;

        if (result === "running" || result === "pending") {
          ongoingMethod?.(response);
          this.scheduleTaskPoll(taskUrl, interval);
        } else {
          clearTimeout(this.pollTimers[taskUrl]);
          delete this.pollTimers[taskUrl];
          delete this.pollRequests[taskUrl];

          finalMethod?.(response);
        }
      } catch (error) {
        if (this.isConnectionError(error)) {
          this.modalError(error);
          return;
        }
        this.$emit("error", error);
        if (modalErrors) {
          this.modalError(error);
        }
        clearTimeout(this.pollTimers[taskUrl]);
        delete this.pollTimers[taskUrl];
        delete this.pollRequests[taskUrl];

        finalMethod?.();
      }
    },
    terminateAction(taskUrl) {
      axios.delete(taskUrl, { baseURL: this.baseUri });
    },
    async findOngoingActions(thing, action) {
      let url = this.thingActionUrl(thing, action);
      try {
        return await axios.get(url);
      } catch (error) {
        console.warn("checkExistingTasks: request failed", error);
        return null;
      }
    },
    /**
     * Find and ongoing Action and return its task response.
     *
     * Returns null if there is no ongoing action
     */
    async getOngoingAction(thing, action) {
      let response = await this.findOngoingActions(thing, action);
      // Exit if response is null, due to an error.
      if (response == null) return null;
      // Check for a task that is ongoing.
      // We can't handle multiple tasks ongoing, so this picks the first.
      // ?? Is the "Nullish Coalescing-Operator" to turn undefined into null.
      return response.data.find((t) => ["pending", "running"].includes(t.status)) ?? null;
    },

    async getThingEndpoint(thing, endpoint) {
      let url = `${this.baseUri}/${thing}/${endpoint}`;
      try {
        const response = await axios.get(url);
        return response.data;
      } catch {
        return undefined;
      }
    },
  },
  watch: {
    networkAvailable(isAvailable) {
      if (!isAvailable) {
        // Clear browser-side timers only.
        // Do not send any request to stop a microscope task.
        Object.values(this.pollTimers).forEach((timer) => {
          clearTimeout(timer);
        });

        this.pollTimers = {};
        return;
      }

      // Recheck every task that was being polled before disconnection.
      for (const taskUrl of Object.keys(this.pollRequests)) {
        this.scheduleTaskPoll(taskUrl, 0);
      }
    },
  },
};

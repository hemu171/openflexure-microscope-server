<template>
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div class="control-component uk-padding-small">
      <div v-if="!taskStarted" class="uk-padding-small">
        <slot name="controls"></slot>
      </div>
      <div v-if="taskStarted">
        <h2 v-if="taskInfoTitle" style="text-align: center">{{ taskInfoTitle }}</h2>
        <mini-stream-display v-if="taskInfoStream" />
        <action-log-display id="log-display" :log="log" :task-status="taskStatus" />
        <action-button
          v-if="taskRunning"
          :thing="thing"
          :action="action"
          submit-label=""
          :can-terminate="true"
          @completed="$emit('completed')"
          @update:task-status="taskStatus = $event"
          @update:progress="progress = $event"
          @update:log="log = $event"
        />
        <button
          v-if="!taskRunning"
          type="button"
          class="uk-button uk-width-1-1 uk-position-relative"
          @click="closeTask"
        >
          Close
        </button>
        <slot name="task-info"></slot>
      </div>
    </div>
    <div class="main-view uk-width-expand uk-height-1-1">
      <slot></slot>
    </div>
  </div>
</template>

<script>
import actionLogDisplay from "../labThingsComponents/actionLogDisplay.vue";
import MiniStreamDisplay from "../genericComponents/miniStreamDisplay.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";

export default {
  name: "ActionTab",

  components: {
    actionLogDisplay,
    MiniStreamDisplay,
    ActionButton,
  },

  props: {
    action: {
      type: String,
      required: true,
    },
    thing: {
      type: String,
      required: true,
    },
    taskStarted: {
      type: Boolean,
      required: true,
    },
    taskInfoTitle: {
      type: String,
      required: false,
      default: null,
    },
    taskInfoStream: {
      type: Boolean,
      required: false,
      default: false,
    },
  },

  emits: ["closeTask", "completed"],

  data() {
    return {
      taskStatus: "pending",
      progress: null,
      log: [],
    };
  },

  computed: {
    taskRunning() {
      return (this.taskStatus == "running") | (this.taskStatus == "pending");
    },
  },

  methods: {
    closeTask() {
      // Reset task status to pending so that it is re-read next time an action starts.
      this.taskStatus = "pending";
      this.log = [];
      this.$emit("closeTask");
    },
  },
};
</script>

<style scoped>
.control-component {
  width: 33%;
}
#log-display {
  height: 20em;
}
</style>

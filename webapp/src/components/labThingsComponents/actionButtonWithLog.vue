<template>
  <action-log-display :log="log" :task-status="taskStatus" />
  <div class="action-button-container">
    <action-button
      v-bind="$attrs"
      @update:log="log = $event"
      @update:task-status="taskStatus = $event"
    />
  </div>
</template>

<script>
import ActionButton from "@/components/labThingsComponents/actionButton.vue";
import ActionLogDisplay from "@/components/labThingsComponents/actionLogDisplay.vue";

export default {
  name: "ActionButtonWithLog",

  components: {
    ActionButton,
    ActionLogDisplay,
  },

  inheritAttrs: false,

  data() {
    return {
      log: [],
      taskStatus: null,
    };
  },
};
</script>

<style scoped>
.action-button-container {
  padding: 4px;
  display: flex;
  justify-content: center;
}
</style>

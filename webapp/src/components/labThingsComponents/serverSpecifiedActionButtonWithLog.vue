<template>
  <action-button-with-log
    :thing="actionData.thing"
    :action="actionData.action"
    :submit-data="actionData.submit_data"
    :poll-interval="actionData.poll_interval"
    :submit-label="actionData.submit_label"
    :can-terminate="actionData.can_terminate"
    :requires-confirmation="actionData.requires_confirmation"
    :confirmation-message="actionData.confirmation_message"
    :button-primary="actionData.button_primary"
    :is-disabled="actionData.disabled"
    :modal-progress="actionData.modal_progress"
    :stream-with-modal="actionData.stream_with_modal"
    :is-broken="actionData.broken"
    :tooltip="actionData.tooltip"
    @task-started="actionStarted"
    @response="actionResponse"
    @error="modalError"
    @finished="actionFinished"
    @action-modal-closed="actionModalClosed"
  />
</template>

<script>
import ServerSpecifiedActionButton from "./serverSpecifiedActionButton.vue";
import ActionButtonWithLog from "./actionButtonWithLog.vue";

export default {
  name: "ServerSpecifiedActionButtonWithLog",
  components: {
    ActionButtonWithLog,
  },
  extends: ServerSpecifiedActionButton,
};
</script>

<style lang="less"></style>

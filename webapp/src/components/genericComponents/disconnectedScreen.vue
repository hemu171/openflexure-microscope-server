<template>
  <div class="disconnected-screen">
    <span class="material-symbols-outlined disconnected-icon"> wifi_off </span>

    <h2>Microscope currently disconnected</h2>

    <p>Unable to communicate with the microscope server.</p>

    <p class="uk-text-muted">Trying to reconnect...</p>

    <span class="uk-text-small uk-text-muted"> Checking connection every second </span>
  </div>
</template>

<script>
export default {
  name: "DisconnectedScreen",
};
</script>

<style scoped>
.disconnected-screen {
  height: 100%;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 24px;
  box-sizing: border-box;
}

.disconnected-icon {
  font-size: 64px;
  margin-bottom: 20px;
  color: #a00;
}
</style>

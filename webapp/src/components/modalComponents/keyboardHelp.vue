<template>
  <div
    id="modal-center"
    ref="modal"
    class="uk-flex-top"
    aria-labelledby="keyboard-help-title"
    uk-modal
  >
    <div class="uk-modal-dialog uk-modal-body uk-margin-auto-vertical">
      <button class="uk-modal-close-default" type="button" uk-close></button>
      <h2 id="keyboard-help-title" class="uk-modal-title">Keyboard shortcuts</h2>
      <table class="uk-table uk-table-small uk-table-divider uk-margin-remove-bottom">
        <thead>
          <tr>
            <th scope="col" class="uk-table-shrink">Shortcut</th>
            <th scope="col">Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="shortcut in keyboardManual" :key="shortcut.shortcut">
            <td class="uk-text-nowrap">
              <kbd class="keyboard-help-key">{{ shortcut.shortcut }}</kbd>
            </td>
            <td>{{ shortcut.description }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
import UIkit from "uikit";

const keyboardManual = [
  { shortcut: "←↑→↓", description: "Move the microscope stage" },
  { shortcut: "pgup / pgdn", description: "Move the microscope focus" },
  { shortcut: "c", description: "Take a capture" },
  { shortcut: "a", description: "Fast autofocus" },
  { shortcut: "shift+↑ / shift+↓", description: "Switch tab" },
  { shortcut: "?", description: "Toggle keyboard shortcuts" },
];

export default {
  name: "KeyboardHelp",

  data() {
    return { keyboardManual };
  },

  methods: {
    toggle() {
      const helpModal = this.$refs.modal;
      // If this modal is open then toggle so that it closes
      if (helpModal.classList.contains("uk-open")) {
        UIkit.modal(helpModal).toggle();
        return;
      }
      // If closed, avoid replacing another overlay.
      const openOverlay = document.querySelector(
        ".uk-modal.uk-open, .uk-lightbox.uk-open, dialog[open], .driver-active",
      );
      if (openOverlay) {
        return;
      }
      UIkit.modal(helpModal).toggle();
    },
  },
};
</script>

<style scoped>
.keyboard-help-key {
  padding: 2px 6px;
  border: 1px solid currentcolor;
  border-radius: 4px;
  color: inherit;
  background: transparent;
}
</style>

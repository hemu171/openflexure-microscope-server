<template>
  <div class="uk-card">
    <div class="uk-card-body" :class="{ 'thumbnail-only-card': thumbnailOnly }">
      <div
        class="uk-card-media-top uk-flex uk-flex-center uk-flex-middle"
        :class="{ 'thumbnail-only-container': thumbnailOnly }"
      >
        <div class="uk-padding-remove">
          <img
            id="thumbnail-stitched-image"
            :class="[viewerAvailable ? 'clickable' : 'disabled', thumbnailOnly && 'thumbnail-only']"
            class="thumbnail-fit"
            :src="thumbnailPath"
            onerror="this.src = '/titleiconpink.svg'"
            @click="viewerAvailable && requestViewer()"
          />
        </div>
      </div>
      <template v-if="!thumbnailOnly">
        <h3 class="uk-card-title gallery-card-title">{{ itemData.name }}</h3>
        <div class="button-container">
          <!-- Download button or buttons -->
          <server-specified-download-button
            v-if="itemData.download_buttons?.length === 1"
            class="uk-width-1"
            :button-data="itemData.download_buttons[0]"
          />
          <button-menu v-else-if="itemData.download_buttons?.length > 1" v-slot="{ close }">
            <server-specified-download-button
              v-for="(button, index) in itemData.download_buttons"
              :key="index"
              class="uk-width-1"
              :button-data="button"
              @click="close()"
            />
          </button-menu>
          <!-- End of download buttons -->
          <button class="uk-button uk-button-default uk-width-1-1" @click="deleteItem">
            Delete
          </button>
          <!-- Action button or buttons -->
          <server-specified-action-button
            v-if="itemData.card_actions?.length === 1"
            class="uk-width-1"
            :action-data="itemData.card_actions[0]"
            @finished="onActionFinished(itemData.card_actions[0])"
            @action-modal-closed="onActionModalClosed(itemData.card_actions[0])"
          />
          <button-menu v-else-if="itemData.card_actions?.length > 1" v-slot="{ close }">
            <server-specified-action-button
              v-for="(actionData, index) in itemData.card_actions"
              :key="index"
              class="uk-width-1"
              :action-data="actionData"
              @finished="onActionFinished(actionData)"
              @action-modal-closed="onActionModalClosed(actionData)"
              @click="close()"
            />
          </button-menu>
          <!-- End of action buttons -->
          <button
            v-if="itemData.viewer_data != null"
            class="uk-button uk-button-default uk-width-1-1"
            @click="requestViewer"
          >
            View
          </button>
        </div>
        <div class="item-info">
          <ul>
            <li v-if="itemData.gallery_info.number_of_images">
              {{ itemData.gallery_info.number_of_images }} images
            </li>
            <li>Created: {{ formatDate(itemData.created) }}</li>
            <li v-if="itemData.gallery_info.duration">
              Duration: {{ formatDuration(itemData.gallery_info.duration) }}
            </li>
          </ul>
        </div>
      </template>
      <div
        v-if="itemData.card_type === 'Scan'"
        :class="{ 'thumbnail-only-warning': thumbnailOnly }"
      >
        <ul>
          <li v-if="itemData.gallery_info.number_of_images < 2" class="warning-msg">
            Not enough images to stitch
          </li>
          <li
            v-else-if="!itemData.gallery_info.dzi && itemData.gallery_info.stitch_available"
            class="alert-msg"
          >
            Interactive preview not available
          </li>
          <li v-else-if="!itemData.gallery_info.stitch_available" class="alert-msg">
            High quality stitch not available
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import ButtonMenu from "@/components/genericComponents/buttonMenu.vue";
import ServerSpecifiedDownloadButton from "../../labThingsComponents/serverSpecifiedDownloadButton.vue";
import ServerSpecifiedActionButton from "../../labThingsComponents/serverSpecifiedActionButton.vue";
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
import { formatDate, formatDuration } from "@/js_utils/formatter.mjs";

// Export main app
export default {
  name: "GalleryCard",
  components: {
    ServerSpecifiedDownloadButton,
    ServerSpecifiedActionButton,
    ButtonMenu,
  },

  props: {
    itemData: {
      type: Object,
      required: true,
    },
    thumbnailOnly: {
      type: Boolean,
      default: false,
      required: false,
    },
  },

  emits: ["viewer-requested", "update-requested"],

  computed: {
    ...mapState(useSettingsStore, ["baseUri"]),
    dataUri() {
      return `${this.baseUri}/data`;
    },
    downloadUrl() {
      if (this.itemData.card_type === "Scan")
        return `${this.dataUri}/${this.itemData.path}/${this.itemData.gallery_info.stitched_jpeg}`;
      return `${this.dataUri}/${this.itemData.path}`;
    },
    thumbnailPath() {
      return `${this.dataUri}/${this.itemData.thumbnail_source}`;
    },
    /**
     * Return True if there is a viewer available for this card's data.
     */
    viewerAvailable() {
      if (this.itemData.card_type === "Scan") return Boolean(this.itemData?.gallery_info.dzi);
      return true;
    },
  },

  methods: {
    formatDate,
    formatDuration,
    onActionFinished(action) {
      // No modal will appear, so refresh immediately.
      // It is important not to refresh if there is a modal open, as the modal may
      // lose the context of the component that created it, making it hard to close.
      if (!action.modal_progress) {
        this.$emit("update-requested");
      }
    },
    onActionModalClosed(action) {
      // Only refresh after the modal closes if there was one.
      if (action.modal_progress) {
        this.$emit("update-requested");
      }
    },
    requestViewer() {
      // Notify parent that thumbnail was clicked
      this.$emit("viewer-requested", this.itemData);
    },
    async deleteItem() {
      try {
        await this.modalConfirm(`Are you sure you want to delete ${this.itemData.name}?`);
        await axios.delete(`${this.baseUri}/${this.itemData.delete_endpoint}`);
        this.$emit("update-requested");
        this.modalNotify(`Deleted ${this.itemData.name}`);
      } catch (e) {
        // if the confirmation was cancelled, it's rejected with null error
        if (e) this.modalError(e);
      }
    },
  },
};
</script>
<style lang="less" scoped>
ul {
  display: block;
  text-align: center;
  list-style-type: none;
  margin: 5px 0 10px;
  padding: 0;
}

.warning-msg {
  color: red;
  text-align: center;
  font-weight: bold;
}

.alert-msg {
  color: orange;
  text-align: center;
  font-weight: bold;
}

.gallery-card-buttons {
  width: 100%;
}

.gallery-card-title {
  text-align: center;
}

.thumbnail-only-card {
  width: auto;
}

.thumbnail-only-container {
  height: 150px;
  width: 150px;
}

.thumbnail-only-warning {
  width: 150px;
}

.thumbnail-fit {
  max-height: 120px;
  max-width: 240px;
  object-fit: contain;
  overflow-y: hidden;
}

.thumbnail-fit.thumbnail-only {
  max-height: 150px;
  max-width: 150px;
}

.clickable {
  cursor: pointer;
}

.disabled {
  cursor: not-allowed;
}
</style>

# StreamSource

## Props

| Prop name | Description | Type    | Values | Default |
| --------- | ----------- | ------- | ------ | ------- |
| toggle    |             | boolean | -      | false   |

---
# MiniStreamDisplay

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| streamId  |             | string | -      |         |

---
# PaginateLinks

## Props

| Prop name   | Description | Type   | Values | Default |
| ----------- | ----------- | ------ | ------ | ------- |
| totalPages  |             | number | -      |         |
| currentPage |             | number | -      |         |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| changePage |            |

---
# ProgressBar

## Events

| Event name | Properties                                     | Description |
| ---------- | ---------------------------------------------- | ----------- |
| set-tab    | **&lt;anonymous1&gt;** `undefined` - undefined |

---
# SimpleAccordion

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| title     |             | string | -      |         |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# TabContent

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| tabID             |             | string  | -      |         |
| currentTab        |             | string  | -      |         |
| requireConnection |             | boolean | -      |         |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# TabIcon

## Props

| Prop name         | Description | Type    | Values | Default   |
| ----------------- | ----------- | ------- | ------ | --------- |
| tabID             |             | string  | -      |           |
| title             |             | string  | -      | undefined |
| showTitle         |             | boolean | -      | true      |
| showTooltip       |             | boolean | -      | true      |
| currentTab        |             | string  | -      |           |
| clickCallback     |             | func    | -      | null      |
| requireConnection |             | boolean | -      |           |

## Events

| Event name | Properties                                     | Description |
| ---------- | ---------------------------------------------- | ----------- |
| set-tab    | **&lt;anonymous1&gt;** `undefined` - undefined |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# ActionButton

## Props

| Prop name            | Description | Type          | Values | Default       |
| -------------------- | ----------- | ------------- | ------ | ------------- |
| action               |             | string        | -      |               |
| thing                |             | string        | -      |               |
| forceId              |             | string\|null  | -      | null          |
| forceUrl             |             | string\|null  | -      | null          |
| submitData           |             | object\|array | -      | () =&gt; ({}) |
| pollInterval         |             | number        | -      | 1             |
| submitLabel          |             | string        | -      | "Submit"      |
| canTerminate         |             | boolean       | -      | true          |
| requiresConfirmation |             | boolean       | -      | false         |
| confirmationMessage  |             | string        | -      | "Start task?" |
| buttonPrimary        |             | boolean       | -      | true          |
| submitOnEvent        |             | string        | -      | null          |
| modalProgress        |             | boolean       | -      | false         |
| isDisabled           |             | boolean       | -      | false         |
| isBroken             |             | boolean       | -      | false         |
| streamWithModal      |             | boolean       | -      | false         |

## Events

| Event name         | Properties                                     | Description |
| ------------------ | ---------------------------------------------- | ----------- |
| update:progress    |                                                |
| update:taskStarted |                                                |
| update:taskRunning |                                                |
| update:log         |                                                |
| update:taskStatus  |                                                |
| submit             |                                                |
| taskStarted        | **&lt;anonymous1&gt;** `undefined` - undefined |
| taskRunning        |                                                |
| response           |                                                |
| completed          |                                                |
| cancelled          |                                                |
| finished           |                                                |
| error              |                                                |

---
# ActionLogDisplay

## Props

| Prop name          | Description | Type    | Values | Default |
| ------------------ | ----------- | ------- | ------ | ------- |
| taskStatus         |             | string  | -      |         |
| log                |             | array   | -      |         |
| collapsedByDefault |             | boolean | -      | true    |

## Methods

### toggleLog

> Toggles the log visibility and scrolls to the bottom if opened.

### onMouseEnter

> Sets the userIsHovering state to true when the mouse enters the log area.

### onMouseLeave

> Sets the userIsHovering state to false when the mouse leaves the log area.

### scrollToBottom

> Scrolls the log container to the bottom unless the user is hovering over it.

---
# ActionProgressBar

## Props

| Prop name  | Description | Type    | Values | Default |
| ---------- | ----------- | ------- | ------ | ------- |
| progress   |             | number  | -      | null    |
| taskStatus |             | string  | -      |         |
| inButton   |             | boolean | -      | false   |

---
# ActionStatusModal

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| title         |             | string  | -      |         |
| log           |             | array   | -      |         |
| progress      |             | number  | -      | null    |
| canTerminate  |             | boolean | -      |         |
| taskRunning   |             | boolean | -      |         |
| taskStarted   |             | boolean | -      |         |
| taskStatus    |             | string  | -      |         |
| displayStream |             | boolean | -      | false   |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| terminateTask |            |

---
# EndpointButton

## Props

| Prop name       | Description | Type    | Values | Default         |
| --------------- | ----------- | ------- | ------ | --------------- |
| buttonPrimary   |             | boolean | -      | true            |
| url             |             | string  | -      |                 |
| isDisabled      |             | boolean | -      | false           |
| destinationName |             | string  | -      | null            |
| buttonLabel     |             | string  | -      | "Download File" |

---
# InputFromSchema

## Props

| Prop name  | Description | Type    | Values | Default   |
| ---------- | ----------- | ------- | ------ | --------- |
| dataSchema |             | object  | -      |           |
| modelValue |             | null    | -      | undefined |
| label      |             | string  | -      | ""        |
| animate    |             | boolean | -      | null      |
| options    |             | object  | -      | null      |
| step       |             | number  | -      | null      |

## Events

| Event name     | Properties | Description |
| -------------- | ---------- | ----------- |
| requestUpdate  |            |
| sendValue      |            |
| animationShown |            |

---
# PropertyControl

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| label         |             | string  | -      | ""      |
| propertyName  |             | string  | -      |         |
| thingName     |             | string  | -      |         |
| readBack      |             | boolean | -      | false   |
| readBackDelay |             | number  | -      | 1000    |
| options       |             | object  | -      | null    |
| step          |             | number  | -      | null    |
| isBroken      |             | boolean | -      | false   |

---
# ServerSpecifiedActionButton

## Props

| Prop name  | Description | Type   | Values | Default |
| ---------- | ----------- | ------ | ------ | ------- |
| actionData |             | object | -      |         |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| response      |            |
| finished      |            |
| requestUpdate |            |

---
# ServerSpecifiedInterface

## Props

| Prop name | Description | Type  | Values | Default |
| --------- | ----------- | ----- | ------ | ------- |
| elements  |             | array | -      |         |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| requestUpdate |            |

---
# ServerSpecifiedPropertyControl

## Props

| Prop name    | Description | Type   | Values | Default |
| ------------ | ----------- | ------ | ------ | ------- |
| propertyData |             | object | -      |         |

---
# SyncPropertyButton

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| click      |            |

---
# CalibrationWizard

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| onClose    |            |

---
# CalibrationWizardTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| title       |             | string  | -      | null    |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |
| steps       |             | array   | -      |         |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| back       |            |
| next       |            |

---
# CameraMainCalibrationStep

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| awaiting-user |            |

---
# CameraCalibrationTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# CameraStageMappingTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# CSMMainCalibrationStep

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| awaiting-user |            |

---
# SingleStepTask

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| stepComponent |             | object  | -      |         |
| stepProps     |             | object  | -      | {}      |
| title         |             | string  | -      | null    |
| first         |             | boolean | -      |         |
| final         |             | boolean | -      |         |
| startOnLast   |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# StepTemplateWithStream

## Slots

| Name         | Description | Bindings |
| ------------ | ----------- | -------- |
| default      |             |          |
| below-stream |             |          |

---
# ActionTab

## Props

| Prop name      | Description | Type         | Values | Default |
| -------------- | ----------- | ------------ | ------ | ------- |
| action         |             | string       | -      |         |
| thing          |             | string       | -      |         |
| taskId         |             | string\|null | -      |         |
| taskUrl        |             | string\|null | -      |         |
| taskInfoTitle  |             | string       | -      | null    |
| taskInfoStream |             | boolean      | -      | false   |

## Events

| Event name              | Properties                                     | Description |
| ----------------------- | ---------------------------------------------- | ----------- |
| completed               |                                                |
| closeTask               |                                                |
| actionStartedExternally | **&lt;anonymous1&gt;** `undefined` - undefined |

## Slots

| Name      | Description | Bindings |
| --------- | ----------- | -------- |
| controls  |             |          |
| task-info |             |          |
| default   |             |          |

---
# StageControlButtons

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showDpad          |             | boolean | -      | true    |
| showFocusControls |             | boolean | -      | true    |

---
# GalleryCard

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| itemData  |             | object | -      |         |

## Events

| Event name       | Properties | Description |
| ---------------- | ---------- | ----------- |
| viewer-requested |            |
| update-requested |            |

---
# OpenSeadragonViewer

## Props

| Prop name  | Description | Type   | Values | Default |
| ---------- | ----------- | ------ | ------ | ------- |
| src        |             | string | -      |         |
| brightness |             | number | -      |         |
| contrast   |             | number | -      |         |
| saturation |             | number | -      |         |

## Events

| Event name          | Properties | Description |
| ------------------- | ---------- | ----------- |
| entering-fullscreen |            |

---
# ScanViewerModal

## Props

| Prop name    | Description | Type   | Values | Default |
| ------------ | ----------- | ------ | ------ | ------- |
| selectedScan |             | object | -      | null    |

---
# GalleryContent

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| scrollTop  |            |

---
# LoggingContent

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| scrollTop  |            |

---
# CameraCalibrationSettings

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showExtraSettings |             | boolean | -      | true    |
| cameraUri         |             | string  | -      |         |

## Events

| Event name     | Properties | Description |
| -------------- | ---------- | ----------- |
| actionFinished |            |

---
# CSMCalibrationSettings

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showExtraSettings |             | boolean | -      | true    |

## Events

| Event name          | Properties | Description |
| ------------------- | ---------- | ----------- |
| recalibrateResponse |            |

---
# StreamDisplay

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| streamId  |             | string | -      |         |

---
# MatrixDisplay

## Props

| Prop name     | Description | Type   | Values | Default |
| ------------- | ----------- | ------ | ------ | ------- |
| matrix        |             | array  | -      |         |
| bracketHeight |             | number | -      | 3       |

---

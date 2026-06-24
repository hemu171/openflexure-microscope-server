# AppContent

---
# mockComponent

---
# SlideScanContent

---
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
# LoadingContent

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

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
# CamExplanationStep

---
# CameraFocusStep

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

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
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

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
# CsmExplanation

---
# CSMFocusStep

---
# CSMMainCalibrationStep

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| awaiting-user |            |

---
# FinalStep

---

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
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

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
# StepTemplateWithStream

## Slots

| Name         | Description | Bindings |
| ------------ | ----------- | -------- |
| default      |             |          |
| below-stream |             |          |

---

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
# WelcomeStep

---

# The Calibration Wizard Components

## Tasks vs Steps

The components for the wizard uses the terms "Task" and "Step" to divide up the wizard's behaviour:

- **Task**: A task is what we want to achieve. Such as "Calibrate the camera" or "Run camera stage mapping", there are multiple things to do for these complex tasks. A task can also be as simple as "welcome the user to their microscope."
- **Step**: A single page/pane of information shown to the user. The components for these can be as simple as a single `<div>` with no javascript logic.

This is done to allow complex tasks like camera stage mapping to have multiple steps:

1. An explanation and telling the user what sample to get
2. An interface for focusing
3. Actually running camera stage mapping

None of these individual steps makes sense in the wizard on their own, hence the need for the "Task" grouping. By grouping the steps we can:

- Easily include/exclude tasks based on state
- Have a consistent subtitle during a task
- Skip entire task rather than make the user click next through each pane of the task (not yet implemented)

Some simple tasks such as the welcome screen will have only one step.

## Components

### The main wizard component

The calibration wizard is a modal. The top level component in `calibrationWizard.vue` handles:

- Creating a modal
- Checking which Things that have calibration tasks are on the server
- Checking which of these Things need calibrating
- Starting modal on startup if not all Things are calibrated (with a welcome screen and just those tasks)
- Starting the modal when launched from settings, with all tasks but no welcome screen.
- Before starting the modal, a list of task components is dynamically generated.

### The main task component

The main task component `calibrationWizardTask.vue` is used to create multi-step tasks. Rather than using it directly it should be wrapped by a new component that:

- Forwards all the props
- Forwards the events back to the wizard
- Creates a list of steps.

Examples of this pattern are in `cameraCalibrationTask.vue` and `cameraStageMappingTask.vue`.

### The single step task component

For simple tasks with only one step there is no need to make both a specific task component. Instead `singleStepTask.vue` can be used, the step component can be supplied as a prop.

This is used in the main wizard to create the welcome screen and the final page.

## stepTemplateWithStream

Step components are simple enough that generally there is no need for a template. However, a number of steps have mini-stream views. To keep these consistent `stepTemplateWithStream.vue` can be used.

The template puts component content above the stream view, by default. But extra information can be added to the area below the stream by using the `<template #below-stream>` tag.

For example:

```html
<template>
  <stepTemplateWithStream>
    <p>
      <b>This is above the stream.</b>
    </p>
    <template #below-stream>
      <div>This text is below the stream</div>
    </template>
  </stepTemplateWithStream>
</template>
```

Note: Vue seems to get angry if the HTML within the `<template #below-stream>` tag is not all contained in a single `<div>`
# StatusPane

---
# AboutContent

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
# AutofocusControl

---
# PaneControl

---
# PaneControl

---
# StageControlButtons

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showDpad          |             | boolean | -      | true    |
| showFocusControls |             | boolean | -      | true    |

---
# ControlContent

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
# PowerContent

---
# CameraSettings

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
# CSMSettings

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
# DisplaySettings

---
# AppSettings

---
# StreamSettings

---
# StageControlSettings

---
# StageSettings

---
# SettingsContent

---
# SlideScanControls

---
# SlideScanContent

---
# StreamDisplay

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| streamId  |             | string | -      |         |

---
# ViewContent

---
# MatrixDisplay

## Props

| Prop name     | Description | Type   | Values | Default |
| ------------- | ----------- | ------ | ------ | ------- |
| matrix        |             | array  | -      |         |
| bracketHeight |             | number | -      | 3       |

---

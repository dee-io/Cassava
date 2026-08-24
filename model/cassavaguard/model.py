"""The modified EfficientNetB3 classifier (Section 3.5, Figure 3.2).

Architecture
------------
    Input (300 x 300 x 3, pixel values already rescaled to [0, 1])
      -> Rescaling to the backbone's expected [0, 255] range
      -> EfficientNetB3 (ImageNet, stock top removed)   -> 10 x 10 x 1536
      -> GlobalAveragePooling2D                         -> 1536-d
      -> [BatchNormalization]                             (optional)
      -> Dense(512, ReLU) -> Dropout(0.5)
      -> Dense(5, softmax)

What "modified" means
---------------------
EfficientNetB3 as published is a 1000-class ImageNet classifier. Three changes
adapt it to cassava disease detection:

1. **Replaced top.** The original classifier is discarded and a regularised
   head - pooling, an optional normalisation step, a 512-unit ReLU bottleneck,
   dropout at 0.5, and a 5-way softmax - is trained in its place.
2. **Rescaled input.** The network takes images in [0, 1] (Section 3.3.2) so
   the mobile client only has to divide by 255; the conversion back to the
   scale the ImageNet weights expect happens inside the graph.
3. **Partial fine-tuning.** Only the upper fraction of the backbone is
   unfrozen in phase 2, with batch-normalisation statistics held fixed
   (Section 3.6).

Why EfficientNetB3
------------------
B3 sits at the point on the EfficientNet compound-scaling curve where accuracy
is still rising steeply but the parameter count (~12M) remains small enough to
quantise to a phone-sized TFLite model. Its 300 x 300 native resolution also
preserves more of the fine leaf texture - the vein chlorosis of CBSD, the
speckling of CGM - than the 224 x 224 inputs used by smaller backbones.
"""

from __future__ import annotations

import logging

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from .config import NUM_CLASSES, DataConfig, ModelConfig

LOGGER = logging.getLogger(__name__)

BACKBONE_NAME = "efficientnetb3_backbone"


def _build_backbone(
    input_shape: tuple[int, int, int], weights: str | None
) -> keras.Model:
    """Instantiate EfficientNetB3, naming it if the installed Keras allows it.

    Keras 3 accepts ``name`` on the application constructors; Keras 2 does not,
    and its models cannot be renamed after construction. ``get_backbone``
    therefore matches on a name *substring* so both behave identically.
    """
    try:
        return keras.applications.EfficientNetB3(
            input_shape=input_shape,
            include_top=False,
            weights=weights,
            name=BACKBONE_NAME,
        )
    except TypeError:
        return keras.applications.EfficientNetB3(
            input_shape=input_shape, include_top=False, weights=weights
        )


def build_model(
    data_cfg: DataConfig | None = None,
    model_cfg: ModelConfig | None = None,
) -> keras.Model:
    """Assemble the classifier with the backbone frozen (training phase 1)."""
    data_cfg = data_cfg or DataConfig()
    model_cfg = model_cfg or ModelConfig()

    inputs = keras.Input(shape=data_cfg.input_shape, name="leaf_image")

    backbone = _build_backbone(data_cfg.input_shape, model_cfg.weights)
    backbone.trainable = False

    # [0, 1] -> [0, 255]: Keras' EfficientNet applies its own normalisation
    # internally and expects raw-scale pixels at the input.
    x = layers.Rescaling(255.0, name="backbone_rescale")(inputs)
    x = backbone(x, training=False)
    x = layers.GlobalAveragePooling2D(name="global_pool")(x)

    if model_cfg.head_batch_norm:
        x = layers.BatchNormalization(name="head_batch_norm")(x)

    if model_cfg.dense_units > 0:
        x = layers.Dense(model_cfg.dense_units, activation="relu", name="dense_1")(x)

    x = layers.Dropout(model_cfg.dropout_rate, name="dropout_1")(x)
    outputs = layers.Dense(
        NUM_CLASSES, activation="softmax", dtype="float32", name="predictions"
    )(x)

    model = keras.Model(inputs=inputs, outputs=outputs, name="cassavaguard_efficientnetb3")
    LOGGER.info(
        "Built modified EfficientNetB3: %d total parameters (%d trainable in phase 1)",
        model.count_params(),
        sum(int(tf.size(w)) for w in model.trainable_weights),
    )
    return model


def get_backbone(model: keras.Model) -> keras.Model:
    """Retrieve the EfficientNetB3 sub-model from an assembled classifier.

    Matches on a name substring rather than an exact name so the lookup works
    whether or not the installed Keras honoured the requested layer name.
    """
    nested = [layer for layer in model.layers if isinstance(layer, keras.Model)]
    for layer in nested:
        if "efficientnet" in layer.name.lower():
            return layer
    raise ValueError(
        f"No EfficientNet backbone in {model.name}; "
        f"nested models are {[layer.name for layer in nested]}"
    )


def unfreeze_for_fine_tuning(
    model: keras.Model, model_cfg: ModelConfig | None = None
) -> keras.Model:
    """Phase 2 of Figure 3.5: unfreeze the *upper* layers of the backbone.

    Lower layers stay frozen because they encode generic edge and texture
    filters that transfer directly from ImageNet. BatchNormalization layers are
    kept frozen throughout: updating their running statistics on small batches
    is a well-known source of instability when fine-tuning at a low learning
    rate.
    """
    model_cfg = model_cfg or ModelConfig()
    backbone = get_backbone(model)
    backbone.trainable = True

    cutoff = int(len(backbone.layers) * (1.0 - model_cfg.fine_tune_fraction))
    for index, layer in enumerate(backbone.layers):
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False
        else:
            layer.trainable = index >= cutoff

    trainable = sum(1 for layer in backbone.layers if layer.trainable)
    LOGGER.info(
        "%s: %d/%d layers unfrozen for fine-tuning",
        backbone.name,
        trainable,
        len(backbone.layers),
    )
    return model


def compile_model(
    model: keras.Model,
    learning_rate: float,
    *,
    loss: str = "categorical_crossentropy",
    label_smoothing: float = 0.0,
) -> keras.Model:
    """Compile with Adam and the metrics required by Section 3.7."""
    loss_fn: str | keras.losses.Loss = loss
    if loss == "categorical_crossentropy" and label_smoothing:
        loss_fn = keras.losses.CategoricalCrossentropy(label_smoothing=label_smoothing)

    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss=loss_fn,
        metrics=[
            keras.metrics.CategoricalAccuracy(name="accuracy"),
            keras.metrics.Precision(name="precision"),
            keras.metrics.Recall(name="recall"),
            keras.metrics.AUC(name="auc", multi_label=False),
        ],
    )
    return model

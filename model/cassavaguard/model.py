"""The hybrid MobileNetV2 + EfficientNetB0 classifier (Section 3.5, Figure 3.1).

Architecture
------------
    Input (224 x 224 x 3, pixel values already rescaled to [0, 1])
      |-- MobileNetV2   (ImageNet, top removed) -> GlobalAveragePooling -> 1280-d
      |-- EfficientNetB0 (ImageNet, top removed) -> GlobalAveragePooling -> 1280-d
      -> Concatenate                                                     -> 2560-d
      -> Dense(512, ReLU) -> Dropout(0.5)
      -> Dense(5, softmax)

Note on backbone preprocessing
------------------------------
Section 3.3.2 fixes the model input at [0, 1], which keeps the mobile client
simple: the React Native app only has to divide by 255. The two backbones,
however, were pre-trained on different input scales, so the conversion is done
*inside the graph* by a per-branch Rescaling layer. This preserves the
documented external contract while feeding each backbone the distribution its
ImageNet weights expect.
"""

from __future__ import annotations

import logging

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from .config import NUM_CLASSES, DataConfig, ModelConfig

LOGGER = logging.getLogger(__name__)

MOBILENET_BRANCH = "mobilenetv2_branch"
EFFICIENTNET_BRANCH = "efficientnetb0_branch"


def _construct(constructor, input_shape, weights, name: str) -> keras.Model:
    """Instantiate a backbone, naming it if the installed Keras allows it.

    Keras 3 accepts ``name`` on the application constructors; Keras 2 does not,
    and its models cannot be renamed after construction. ``get_backbones``
    therefore matches on a name *substring* so both behave identically.
    """
    try:
        return constructor(
            input_shape=input_shape, include_top=False, weights=weights, name=name
        )
    except TypeError:
        return constructor(input_shape=input_shape, include_top=False, weights=weights)


def _build_backbones(
    input_shape: tuple[int, int, int], weights: str | None
) -> tuple[keras.Model, keras.Model]:
    mobilenet = _construct(
        keras.applications.MobileNetV2, input_shape, weights, MOBILENET_BRANCH
    )
    efficientnet = _construct(
        keras.applications.EfficientNetB0, input_shape, weights, EFFICIENTNET_BRANCH
    )
    return mobilenet, efficientnet


def build_hybrid_model(
    data_cfg: DataConfig | None = None,
    model_cfg: ModelConfig | None = None,
) -> keras.Model:
    """Assemble the hybrid model with both backbones frozen (training phase 1)."""
    data_cfg = data_cfg or DataConfig()
    model_cfg = model_cfg or ModelConfig()

    inputs = keras.Input(shape=data_cfg.input_shape, name="leaf_image")

    mobilenet, efficientnet = _build_backbones(data_cfg.input_shape, model_cfg.weights)
    mobilenet.trainable = False
    efficientnet.trainable = False

    # [0, 1] -> [-1, 1] for MobileNetV2.
    mobilenet_input = layers.Rescaling(2.0, offset=-1.0, name="mobilenet_rescale")(inputs)
    # [0, 1] -> [0, 255] for EfficientNetB0, which normalises internally.
    efficientnet_input = layers.Rescaling(255.0, name="efficientnet_rescale")(inputs)

    mobilenet_features = layers.GlobalAveragePooling2D(name="mobilenet_gap")(
        mobilenet(mobilenet_input, training=False)
    )
    efficientnet_features = layers.GlobalAveragePooling2D(name="efficientnet_gap")(
        efficientnet(efficientnet_input, training=False)
    )

    # Feature fusion by concatenation (Section 3.5.1): 1280 + 1280 = 2560.
    fused = layers.Concatenate(name="feature_fusion")(
        [mobilenet_features, efficientnet_features]
    )

    x = layers.Dense(model_cfg.dense_units, activation="relu", name="dense_1")(fused)
    x = layers.Dropout(model_cfg.dropout_rate, name="dropout_1")(x)
    outputs = layers.Dense(NUM_CLASSES, activation="softmax", dtype="float32", name="predictions")(x)

    model = keras.Model(inputs=inputs, outputs=outputs, name="cassavaguard_hybrid")
    LOGGER.info(
        "Built hybrid model: %d total parameters (%d trainable in phase 1)",
        model.count_params(),
        sum(int(tf.size(w)) for w in model.trainable_weights),
    )
    return model


def get_backbones(model: keras.Model) -> tuple[keras.Model, keras.Model]:
    """Retrieve the two backbone sub-models from an assembled hybrid model.

    Matches on a name substring rather than an exact name so the lookup works
    whether or not the installed Keras honoured the requested layer names.
    """
    nested = [layer for layer in model.layers if isinstance(layer, keras.Model)]

    def find(needle: str) -> keras.Model:
        for layer in nested:
            if needle in layer.name.lower():
                return layer
        raise ValueError(
            f"No {needle} backbone in {model.name}; "
            f"nested models are {[layer.name for layer in nested]}"
        )

    return find("mobilenet"), find("efficientnet")


def unfreeze_for_fine_tuning(
    model: keras.Model, model_cfg: ModelConfig | None = None
) -> keras.Model:
    """Phase 2 of Figure 3.5: unfreeze the *upper* layers of both backbones.

    Lower layers stay frozen because they encode generic edge and texture
    filters that transfer directly from ImageNet. BatchNormalization layers are
    kept frozen throughout: updating their running statistics on small batches
    is a well-known source of instability when fine-tuning at a low learning
    rate.
    """
    model_cfg = model_cfg or ModelConfig()
    fraction = model_cfg.fine_tune_fraction

    for backbone in get_backbones(model):
        backbone.trainable = True
        cutoff = int(len(backbone.layers) * (1.0 - fraction))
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

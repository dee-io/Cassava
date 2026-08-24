"""Rewrite the dissertation from the hybrid model to a modified EfficientNetB3.

Two mechanisms:

* PHRASES - substring substitutions applied to every paragraph. Used where a
  sentence stays valid once the architecture is renamed.
* PARAGRAPHS - full replacements keyed by a distinctive prefix. Used where the
  argument itself has to change (the fusion rationale, the model description,
  the results discussion).

Formatting is preserved by rewriting the text of a paragraph's first run and
clearing the others, so paragraph styles, headings and numbering survive.
"""
import shutil
import sys
from pathlib import Path

import docx

SRC = Path(sys.argv[1])
DST = Path(sys.argv[2])
FIGS = Path(sys.argv[3])

TITLE_OLD = ("A Mobile System for Cassava Disease Detection and Classification "
             "Using Hybrid Deep Learning and Leaf Image Analysis")
TITLE_NEW = ("A Mobile System for Cassava Disease Detection and Classification "
             "Using a Modified EfficientNetB3 Deep Learning Model and Leaf Image Analysis")

PHRASES = [
    (TITLE_OLD.upper(), TITLE_NEW.upper()),
    (TITLE_OLD, TITLE_NEW),
    ("hybrid deep learning approach that integrates MobileNetV2 and EfficientNetB0",
     "modified EfficientNetB3 deep learning model"),
    ("hybrid deep learning model combining MobileNetV2 and EfficientNetB0",
     "modified EfficientNetB3 deep learning model"),
    ("hybrid model combining MobileNetV2 and EfficientNetB0",
     "modified EfficientNetB3 model"),
    ("hybrid deep learning approach", "modified EfficientNetB3 deep learning model"),
    ("hybrid deep learning techniques", "transfer learning with a modified EfficientNetB3 architecture"),
    ("lightweight hybrid deep learning techniques", "a lightweight, high-resolution deep learning architecture"),
    ("the proposed hybrid model", "the proposed model"),
    ("the hybrid model", "the proposed model"),
    ("Proposed Hybrid Model vs Baseline Models", "Proposed Model vs Baseline Models"),
    ("Confusion Matrix for the Hybrid Model on the Test Set",
     "Confusion Matrix for the Proposed Model on the Test Set"),
    ("2.4 Feature Fusion Strategies in Hybrid Models",
     "2.4 EfficientNet and Compound Model Scaling"),
    ("2.4 FEATURE FUSION STRATEGIES IN HYBRID MODELS",
     "2.4 EFFICIENTNET AND COMPOUND MODEL SCALING"),
    ("Feature Fusion Strategies in Hybrid Models", "EfficientNet and Compound Model Scaling"),
    ("224 × 224 pixels", "300 × 300 pixels"),
    ("224 × 224", "300 × 300"),
    ("2.3 Convolutional Neural Networks and Machine Learning Algorithms",
     "2.3 Convolutional Neural Networks and Machine Learning Algorithms"),
    ("hybrid MobileNetV2–EfficientNetB0 model", "modified EfficientNetB3 model"),
]

PARAGRAPHS = {
# ---------------------------------------------------------------- Chapter One
"Hybrid deep learning approaches, which integrate": (
"Recent work has shown that the depth, width and input resolution of a network must be "
"scaled together rather than in isolation. EfficientNet applies this principle through "
"compound scaling, achieving substantially higher accuracy than earlier architectures at a "
"fraction of their parameter count, which makes the larger members of the family practical "
"for mobile deployment (Tan & Le, 2019; Alejandro et al., 2025)."),

"This study proposes the development of a mobile-based intelligent cassava disease detection system using a modified": (
"This study proposes the development of a mobile-based intelligent cassava disease detection "
"system using a modified EfficientNetB3 deep learning model. The stock ImageNet classifier of "
"EfficientNetB3 is removed and replaced with a regularised classification head trained on "
"cassava leaf data, and the network is adapted through two-phase transfer learning. The system "
"analyses cassava leaf images and automatically detects disease using advanced image analysis "
"techniques. It is specifically designed for mobile deployment using React Native, enabling "
"farmers to capture leaf images and receive instant disease diagnosis directly on their "
"smartphones (Brahimi et al., 2023; Shaik et al., 2024)."),

"Several researchers have developed deep learning models capable of detecting plant diseases": (
"Several researchers have developed deep learning models capable of detecting plant diseases "
"from leaf images. For instance, Lilhore et al. (2022) proposed an enhanced CNN for cassava leaf "
"disease classification, while Sambasivam et al. (2025) combined DenseNet and EfficientNet "
"features for improved classification. Similarly, Costa-Junior et al. (2025) explored transfer "
"learning techniques for cassava disease detection using multiple CNN architectures. Although "
"these studies achieved promising results, many relied on small, low-resolution backbones "
"operating at 224 × 224 pixels, at which the fine leaf texture that separates visually similar "
"cassava diseases is partially lost."),

"Although AI-based systems for plant disease detection have been developed, many rely on single": (
"Although AI-based systems for plant disease detection have been developed, many rely on "
"backbone networks whose capacity and input resolution are too limited to capture the subtle "
"visual patterns that distinguish one cassava disease from another. Additionally, these systems "
"are often trained on controlled datasets that may not reflect real agricultural environments, "
"and most are not optimised for mobile deployment. Therefore, there is a need for an intelligent "
"system capable of accurately detecting cassava diseases from leaf images using a "
"higher-capacity yet still deployable architecture suitable for real-time mobile application "
"(Che et al., 2025)."),

"The aim of this research is to develop a mobile-based intelligent cassava disease detection system using a modified": (
"The aim of this research is to develop a mobile-based intelligent cassava disease detection "
"system using a modified EfficientNetB3 deep learning model capable of accurately identifying "
"cassava leaf diseases from image data."),

"To build and train a modified": (
"To build and train a modified EfficientNetB3 deep learning model, adapted through a replaced "
"classification head and two-phase transfer learning, for accurate cassava disease detection."),

"To evaluate and benchmark the proposed model performance against state-of-the-art models.": (
"To evaluate and benchmark the performance of the proposed model against state-of-the-art "
"models, including MobileNetV2, EfficientNetB0, VGG-16 and ResNet-50."),

"This research contributes to the growing field of intelligent agricultural systems by applying": (
"This research contributes to the growing field of intelligent agricultural systems by applying "
"a modified, compound-scaled deep learning architecture to cassava disease detection. The "
"proposed system will enable earlier disease detection, allowing farmers to implement timely "
"control measures and reduce crop losses. By developing a mobile-based interface, the system "
"will also make disease diagnosis accessible to farmers lacking expert support, particularly in "
"rural communities across Nigeria and sub-Saharan Africa."),

"Furthermore, by combining MobileNetV2 and EfficientNetB0 in a modified": (
"Furthermore, by adopting EfficientNetB3 with a replaced, regularised classification head, the "
"system achieves a balance between computational efficiency and classification accuracy. "
"EfficientNetB3 delivers markedly higher ImageNet accuracy than the smaller members of its "
"family while remaining compact enough to quantise for smartphone deployment, making it "
"well-suited to real-time use in the field. Overall, the study advances agricultural "
"productivity and food security by providing a practical, intelligent decision-support tool for "
"cassava farmers (Ayalde et al., 2024; Snigdha et al., 2025)."),

"The choice of a modified": (
"The choice of a modified EfficientNetB3 model is specifically motivated by the need for a "
"system that is both accurate and deployable. EfficientNetB3 applies compound scaling to "
"balance network depth, width and input resolution, reaching 81.6% top-1 accuracy on ImageNet "
"with approximately 12 million parameters. Its native 300 × 300 input preserves more of the "
"fine leaf detail — the vein chlorosis of CBSD, the speckling of green mite damage — than the "
"224 × 224 inputs used by smaller architectures. After post-training quantisation the model "
"remains small enough to run entirely on a mid-range smartphone without cloud processing, "
"making the system usable even in areas with poor internet connectivity (Tan & Le, 2019; "
"Lilhore et al., 2022)."),

"Feature Fusion: The process of combining feature representations": (
"Compound Scaling: A model scaling method in which network depth, width and input resolution "
"are increased together using a fixed set of coefficients, rather than scaling any one "
"dimension in isolation."),

"Hybrid Deep Learning Model: A model that combines two or more neural network architectures": (
"Modified Deep Learning Model: A pre-trained network whose original classification layers have "
"been replaced with a task-specific head and whose weights have been partially retrained, "
"adapting it to a new domain without training from scratch."),

"EfficientNetB0: A lightweight convolutional neural network architecture that applies compound scaling": (
"EfficientNetB3: A convolutional neural network from the EfficientNet family that applies "
"compound scaling to balance network depth, width and input resolution, achieving 81.6% top-1 "
"accuracy on ImageNet with approximately 12 million parameters and a native input size of "
"300 × 300 pixels."),

# ---------------------------------------------------------------- Chapter Two
"MobileNetV2 is a lightweight CNN architecture specifically designed for mobile": (
"MobileNetV2 is a lightweight CNN architecture designed for mobile and resource-constrained "
"applications (Sandler, Howard, Zhu, Zhmoginov, & Chen, 2018). It uses depthwise separable "
"convolutions and inverted residuals with linear bottlenecks to reduce parameters and "
"computational cost. Its efficiency comes at the price of representational capacity, and it is "
"used in this study as a baseline against which the proposed model is compared."),

"EfficientNetB0 is the baseline model of the EfficientNet family, applying compound scaling to achieve high accuracy": (
"EfficientNetB0 is the smallest member of the EfficientNet family, applying compound scaling to "
"achieve high accuracy with a relatively small number of parameters (Tan & Le, 2019). It has "
"been widely adopted in plant disease detection tasks, and it serves in this study as the "
"same-family baseline that isolates the contribution of scaling up to B3."),

"Hybrid deep learning models combine two or more neural network architectures to improve": (
"The EfficientNet family was introduced by Tan and Le (2019) to address a long-standing question "
"in convolutional network design: given a fixed budget of additional computation, which "
"dimension of a network should be enlarged? Earlier architectures scaled depth (more layers), "
"width (more channels) or input resolution independently, and each was observed to saturate "
"quickly when scaled alone."),

"Feature fusion is the mechanism through which the outputs of multiple models are combined": (
"Compound scaling resolves this by scaling all three dimensions together according to a fixed "
"ratio governed by a single coefficient. The family is generated by applying successively larger "
"coefficients to a baseline network found through neural architecture search, producing models "
"B0 through B7 of increasing capacity."),

"Concatenation-based fusion is the most widely used approach.": (
"EfficientNetB0, the baseline of the family, attains 77.1% top-1 accuracy on ImageNet with 5.3 "
"million parameters at an input resolution of 224 × 224 pixels. EfficientNetB3 attains 81.6% "
"with 12.2 million parameters at 300 × 300 pixels — a gain of 4.5 percentage points for roughly "
"twice the parameters, still far smaller than architectures such as VGG-16 (138 million "
"parameters) that it outperforms."),

"Attention-based fusion uses learned attention weights": (
"The increase in input resolution is particularly relevant to cassava disease classification. "
"Several of the diagnostic symptoms are fine-grained: the chlorotic mottling along leaf veins in "
"Cassava Brown Streak Disease, and the yellow speckling produced by green mite feeding damage. "
"At 224 × 224 pixels much of this detail is lost to downsampling, whereas B3's 300 × 300 input "
"retains it."),

"Summation and averaging-based fusion combine feature maps": (
"The cost of the larger input is quadratic in resolution: a 300 × 300 image carries "
"approximately 1.8 times the pixels of a 224 × 224 image, increasing both memory use during "
"training and inference time on the device. This trade-off between accuracy and latency is "
"evaluated directly in Section 3.7 against a target of 500 milliseconds per image."),

"In this study, concatenation-based feature fusion was selected as the most appropriate strategy.": (
"In this study EfficientNetB3 was selected as the point on the compound-scaling curve that best "
"balances these considerations. It is substantially more accurate than the smaller members of "
"the family, yet remains small enough after post-training quantisation to be bundled into a "
"mobile application and executed on a mid-range Android handset without cloud support."),

"While previous research has explored convolutional neural networks and transfer learning techniques, limited studies": (
"While previous research has explored convolutional neural networks and transfer learning "
"techniques for cassava disease detection, most studies have adopted small backbones operating "
"at 224 × 224 pixels, and few have examined whether a higher-capacity, higher-resolution "
"architecture can be adapted to run on a smartphone. Furthermore, very few studies have "
"explicitly targeted mobile deployment as a primary design requirement for their disease "
"detection systems."),

"Sambasivam et al. (2025) and Alejandro et al. (2025) both recommended that future research": (
"Sambasivam et al. (2025) and Alejandro et al. (2025) both recommended that future research "
"investigate higher-capacity deep learning architectures for this task, with a particular "
"emphasis on balancing classification accuracy against the computational efficiency needed for "
"practical mobile deployment."),

"Therefore, this study proposes the development of an intelligent mobile-based cassava disease detection system that integrates": (
"Therefore, this study proposes the development of an intelligent mobile-based cassava disease "
"detection system built on a modified EfficientNetB3 architecture. The proposed system aims to "
"improve classification accuracy by exploiting the greater capacity and higher input resolution "
"of B3, while retaining — through partial fine-tuning and post-training quantisation — the "
"computational efficiency required for real-time deployment on Android and iOS smartphones, "
"addressing both the accuracy and accessibility gaps identified in the existing literature."),
}

PARAGRAPHS.update({
# -------------------------------------------------------------- Chapter Three
"The study will utilize deep learning techniques, specifically a modified": (
"The study will utilise deep learning techniques, specifically a modified EfficientNetB3 model, "
"to classify cassava leaf diseases from image data. The system is designed with mobile "
"deployment as a primary objective, ensuring that the final application can run efficiently on "
"smartphones."),

"Feature extraction using MobileNetV2 and EfficientNetB0":
"Feature extraction using the EfficientNetB3 backbone",

"Feature fusion via concatenation":
"Global average pooling of the extracted feature map",

"Classification using fully connected layers":
"Classification using the replaced fully connected head",

"The modified EfficientNetB3 architecture will combine the lightweight efficiency": (
"The proposed architecture adapts EfficientNetB3 to the cassava disease task by removing its "
"original 1000-class ImageNet classifier and replacing it with a regularised classification "
"head trained on cassava leaf data. This retains the transferable visual features learned from "
"ImageNet while allowing the network to specialise, and is expected to improve classification "
"accuracy while remaining computationally efficient enough for mobile deployment. A "
"comprehensive system architecture diagram illustrating the full workflow, data flow and "
"component interactions is presented in Figure 3.1."),

"Figure 3.1: System architecture of the proposed mobile cassava disease detection system": (
"Figure 3.1: System architecture of the proposed mobile cassava disease detection system, "
"showing the complete pipeline from image capture through the modified EfficientNetB3 "
"classifier to React Native mobile deployment. Source: Author's design (2026)."),

"All images in the dataset will be resized to a fixed dimension": (
"All images in the dataset will be resized to a fixed dimension to ensure uniform input size for "
"the deep learning model. The images will be resized to 300 × 300 pixels, the native training "
"resolution of EfficientNetB3. This resolution is a deliberate choice rather than a default: it "
"is the input size at which the ImageNet weights were learned, and it preserves the fine leaf "
"detail that distinguishes visually similar cassava diseases."),

"Image normalization will be applied to scale pixel values": (
"Image normalisation will be applied to scale pixel values into a consistent range. "
"Specifically, pixel values will be divided by 255.0, rescaling them from the original range of "
"[0, 255] to the normalised range of [0, 1]. Fixing the model's external input at [0, 1] keeps "
"the mobile client simple, since the application need only divide by 255; the conversion back "
"to the scale expected by the pre-trained EfficientNet weights is performed by a rescaling layer "
"inside the network itself. This process improves training stability and helps the network "
"learn image features more effectively."),

"The proposed system will utilize a modified EfficientNetB3 architecture.": (
"The proposed system will utilise a modified EfficientNetB3 architecture. The selection of this "
"specific architecture is deliberate and justified by the two competing requirements of this "
"study: the classifier must discriminate between diseases whose symptoms are visually similar, "
"and it must run in real time on a resource-constrained smartphone."),

"MobileNetV2 (Sandler et al., 2018) is a lightweight convolutional neural network specifically designed": (
"EfficientNetB3 (Tan & Le, 2019) is a member of the EfficientNet family, generated by applying "
"compound scaling to a baseline network discovered through neural architecture search. Rather "
"than deepening or widening the network in isolation, compound scaling increases depth, width "
"and input resolution together according to a fixed ratio, which the authors showed to be "
"substantially more parameter-efficient than scaling any single dimension."),

"EfficientNetB0 (Tan & Le, 2019) is the baseline model of the EfficientNet family, applying compound scaling to uniformly": (
"EfficientNetB3 achieves 81.6% top-1 accuracy on ImageNet with approximately 12.2 million "
"parameters at an input resolution of 300 × 300 pixels. For comparison, EfficientNetB0 reaches "
"77.1% with 5.3 million parameters at 224 × 224, and MobileNetV2 reaches 72.0% with 3.4 million "
"parameters. B3 therefore offers a considerable accuracy advantage over the lightweight "
"architectures commonly used in this domain, while remaining an order of magnitude smaller than "
"older networks such as VGG-16 that it outperforms."),

"The combination of these two architectures is motivated by their complementary strengths": (
"The higher input resolution is especially relevant here. Several diagnostic symptoms in "
"cassava are fine-grained — the chlorotic mottling along leaf veins in Cassava Brown Streak "
"Disease, and the yellow speckling caused by green mite feeding — and much of this detail is "
"lost when an image is downsampled to 224 × 224 pixels. Retaining it is expected to improve "
"discrimination between the visually similar disease categories, which is precisely where "
"classification errors concentrate."),

"The modified EfficientNetB3 architecture will be constructed as follows.": (
"The architecture will be constructed as follows. EfficientNetB3 will be loaded with ImageNet "
"pre-trained weights and used as a feature extractor with its top classification layer removed, "
"producing a 10 × 10 × 1536 feature map. A Global Average Pooling layer will collapse this to a "
"fixed-length 1536-dimensional feature vector."),

"Concatenation-based feature fusion was selected over attention-based": (
"This vector will then be passed through the replaced classification head: a fully connected "
"layer of 512 units with ReLU activation, followed by dropout regularisation at a rate of 0.5 to "
"prevent overfitting on the minority disease classes, and finally a softmax output layer "
"producing classification probabilities across the five disease categories. The head is "
"randomly initialised and trained from scratch on the cassava data, which is what adapts the "
"network from its original 1000-class ImageNet task to this five-class problem."),

"The architecture of the proposed modified EfficientNetB3 model includes:":
"The architecture of the proposed modified EfficientNetB3 model includes:",

"Input layer (300 × 300 × 3 RGB image input)":
"Input layer (300 × 300 × 3 RGB image input, pixels normalised to [0, 1])",

"MobileNetV2 feature extraction branch (pre-trained, ImageNet weights)":
"Rescaling layer ([0, 1] → [0, 255] to match the pre-trained weights)",

"EfficientNetB0 feature extraction branch (pre-trained, ImageNet weights)":
"EfficientNetB3 feature extraction backbone (pre-trained, ImageNet weights, top removed)",

"Global Average Pooling on each branch":
"Global Average Pooling (10 × 10 × 1536 → 1536-dimensional vector)",

"Feature fusion layer (concatenation of both branch outputs)":
"Fully connected layer (512 units, ReLU activation)",

"Fully connected (dense) layers with dropout regularization":
"Dropout regularisation (rate = 0.5)",

"Figure 3.2: Layer-by-layer architecture of the proposed modified": (
"Figure 3.2: Layer-by-layer architecture of the proposed modified EfficientNetB3 model, showing "
"the pre-trained backbone, global average pooling, the replaced classification head and the "
"softmax output. Source: Author's design (2026)."),

"The model will be trained using supervised learning with transfer learning applied by initializing": (
"The model will be trained using supervised learning, with transfer learning applied by "
"initialising EfficientNetB3 with its ImageNet pre-trained weights. Training will proceed in two "
"phases: an initial phase in which the backbone weights are frozen and only the replaced "
"classification head is trained, followed by a fine-tuning phase in which the upper 30% of the "
"backbone is unfrozen and trained at a reduced learning rate. Batch normalisation statistics are "
"held fixed throughout, since updating them on small batches at a low learning rate is a known "
"source of instability in transfer learning. Class weights computed from the training set will "
"be applied during training to handle class imbalance. The key training parameters are presented "
"in Table 3.2 below."),

"Figure 3.3: Workflow of image processing and model training, illustrating the full pipeline": (
"Figure 3.3: Workflow of image processing and model training, illustrating the full pipeline "
"from dataset acquisition through two-phase transfer learning, performance evaluation and final "
"TFLite mobile deployment. Source: Author's design (2026)."),

"Figure 3.5: Two-phase transfer learning training strategy. Phase 1 freezes the base model weights": (
"Figure 3.5: Two-phase transfer learning training strategy. Phase 1 freezes the EfficientNetB3 "
"backbone and trains only the replaced classification head (LR = 1e-3). Phase 2 unfreezes the "
"upper 30% of the backbone for fine-tuning at a reduced learning rate (LR = 1e-5). "
"Source: Author's design (2026)."),

# --------------------------------------------------------------- Chapter Four
"The proposed model, combining MobileNetV2 and EfficientNetB0 through concatenation-based feature fusion, was trained": (
"The proposed modified EfficientNetB3 model was trained using the two-phase transfer learning "
"strategy described in Section 3.6. Phase 1 involved training only the newly added "
"classification head while the pre-trained backbone remained frozen. Phase 2 involved "
"fine-tuning the upper 30% of the backbone at a reduced learning rate."),

"Figure 4.3: Performance comparison between the proposed model and baseline models (Projected).": (
"Figure 4.3: Performance comparison between the proposed modified EfficientNetB3 model and "
"baseline models (Projected). Baseline values for VGG-16 and ResNet are adapted from the cited "
"literature; all other values are projected."),

"As illustrated in Figure 4.3, the proposed model is projected to outperform each individual baseline architecture.": (
"As illustrated in Figure 4.3, the proposed model is projected to outperform each baseline "
"architecture. This is consistent with the central hypothesis of this study and with the "
"compound-scaling results of Tan and Le (2019), who reported monotonic accuracy gains from B0 "
"through B7 on ImageNet. The projected improvement over EfficientNetB0 (approximately 2 "
"percentage points) is attributable to the greater capacity and higher input resolution of B3, "
"while the improvement over MobileNetV2 (approximately 3.3 percentage points) reflects the "
"substantially larger representational capacity of the compound-scaled architecture."),

"The proposed model (Objective 2) is projected to achieve a test accuracy in the region of 96-97%": (
"The modified EfficientNetB3 model (Objective 2) is projected to achieve a test accuracy in the "
"region of 96-97%, which would represent a meaningful improvement over the smaller-backbone "
"approaches reported in the literature, supporting the central hypothesis that a "
"higher-capacity, higher-resolution architecture with a replaced classification head improves "
"classification performance on visually similar cassava diseases."),

"The benchmarking exercise (Objective 3) against VGG-16-based and ResNet-based baselines": (
"The benchmarking exercise (Objective 3) against VGG-16-based and ResNet-based baselines, as "
"well as against MobileNetV2 and EfficientNetB0 trained under identical conditions, is projected "
"to confirm that the modified EfficientNetB3 offers a favourable balance of accuracy and "
"computational efficiency relative to existing state-of-the-art models in the cassava disease "
"detection literature."),

"The projected inference latency of approximately 340 milliseconds supports the feasibility": (
"The projected inference latency of approximately 340 milliseconds supports the feasibility of "
"the mobile-based application (Objective 4), suggesting that the TensorFlow Lite-converted "
"model can be integrated into the React Native application while maintaining a responsive user "
"experience suitable for real-time field use. Because the 300 × 300 input carries roughly 1.8 "
"times the pixels of a 224 × 224 input, this latency figure is the metric most in need of "
"confirmation on real hardware."),
})


# Keys matching the ORIGINAL text. Earlier entries were keyed on text that only
# exists after phrase substitution, so they never fired on the first pass.
PARAGRAPHS.update({
"Figure 2.2: Comparison of three feature fusion strategies": (
"Figure 2.2: EfficientNet compound scaling. A single coefficient scales network depth, width and "
"input resolution together; scaling any one dimension alone saturates quickly. "
"Source: Adapted from Tan & Le (2019)."),

"The proposed system will utilize a hybrid deep learning architecture combining MobileNetV2 and EfficientNetB0.": (
"The proposed system will utilise a modified EfficientNetB3 architecture. The selection of this "
"specific architecture is deliberate and justified by the two competing requirements of this "
"study: the classifier must discriminate between diseases whose symptoms are visually similar, "
"and it must run in real time on a resource-constrained smartphone."),

"The hybrid architecture will be constructed as follows.": (
"The architecture will be constructed as follows. EfficientNetB3 will be loaded with ImageNet "
"pre-trained weights and used as a feature extractor with its top classification layer removed, "
"producing a 10 x 10 x 1536 feature map. A Global Average Pooling layer will collapse this to a "
"fixed-length 1536-dimensional feature vector."),

"The hybrid architecture will combine the lightweight efficiency": (
"The proposed architecture adapts EfficientNetB3 to the cassava disease task by removing its "
"original 1000-class ImageNet classifier and replacing it with a regularised classification "
"head trained on cassava leaf data. This retains the transferable visual features learned from "
"ImageNet while allowing the network to specialise, and is expected to improve classification "
"accuracy while remaining computationally efficient enough for mobile deployment. A "
"comprehensive system architecture diagram illustrating the full workflow, data flow and "
"component interactions is presented in Figure 3.1."),

"The architecture of the proposed hybrid model includes:":
"The architecture of the proposed modified EfficientNetB3 model includes:",

"Figure 3.2: Layer-by-layer architecture of the proposed hybrid deep learning model": (
"Figure 3.2: Layer-by-layer architecture of the proposed modified EfficientNetB3 model, showing "
"the pre-trained backbone, global average pooling, the replaced classification head and the "
"softmax output. Source: Author's design (2026)."),

"The study will utilize deep learning techniques, specifically a hybrid model": (
"The study will utilise deep learning techniques, specifically a modified EfficientNetB3 model, "
"to classify cassava leaf diseases from image data. The system is designed with mobile "
"deployment as a primary objective, ensuring that the final application can run efficiently on "
"smartphones."),

"This chapter presents the results obtained from training and evaluating the proposed hybrid": (
"This chapter presents the results obtained from training and evaluating the proposed modified "
"EfficientNetB3 model for cassava disease detection and classification. The chapter reports the "
"training and validation performance of the model, the classification results on the test "
"dataset, a detailed performance evaluation using the metrics defined in Chapter Three, and a "
"comparison between the proposed model and existing baseline models from the reviewed "
"literature. The chapter concludes with a discussion of the findings in relation to the research "
"objectives stated in Chapter One."),

"The proposed hybrid model, combining MobileNetV2 and EfficientNetB0 through concatenation-based feature fusion, was trained": (
"The proposed modified EfficientNetB3 model was trained using the two-phase transfer learning "
"strategy described in Section 3.6. Phase 1 involved training only the newly added "
"classification head while the pre-trained backbone remained frozen. Phase 2 involved "
"fine-tuning the upper 30% of the backbone at a reduced learning rate."),

"The hybrid deep learning model (Objective 2) is projected to achieve a test accuracy": (
"The modified EfficientNetB3 model (Objective 2) is projected to achieve a test accuracy in the "
"region of 96-97%, which would represent a meaningful improvement over the smaller-backbone "
"approaches reported in the literature, supporting the central hypothesis that a "
"higher-capacity, higher-resolution architecture with a replaced classification head improves "
"classification performance on visually similar cassava diseases."),

"Chapter One introduced the background, problem statement, aim, and four specific objectives": (
"Chapter One introduced the background, problem statement, aim, and four specific objectives of "
"the study, alongside its scope, significance, motivation, and key definitions. Chapter Two "
"reviewed relevant literature on cassava diseases, artificial intelligence in agriculture, "
"convolutional neural network architectures, and the compound scaling principle underlying the "
"EfficientNet family, identifying a research gap around the limited use of higher-capacity, "
"mobile-optimised architectures for cassava disease detection in the existing literature. "
"Chapter Three presented the research methodology, detailing the use of the Kaggle Cassava Leaf "
"Disease Classification Dataset, the data preprocessing and augmentation pipeline, the proposed "
"modified EfficientNetB3 architecture with its replaced classification head, the two-phase "
"transfer learning training strategy, and the performance evaluation metrics to be used."),

"Based on the methodology developed and the projected results presented in this study, it can be concluded": (
"Based on the methodology developed and the projected results presented in this study, it can be "
"concluded that a modified EfficientNetB3 deep learning model represents a viable and promising "
"solution for accurate, efficient, and mobile-deployable cassava disease detection. Replacing "
"the network's original ImageNet classifier with a regularised task-specific head, and adapting "
"the backbone through two-phase transfer learning, allows the system to inherit the "
"representational capacity of a compound-scaled architecture while remaining small enough after "
"quantisation to run entirely on a mid-range smartphone. The higher 300 x 300 input resolution "
"is expected to be particularly valuable for the fine-grained symptoms that distinguish "
"visually similar cassava diseases."),

"Further studies could explore the use of more advanced feature fusion strategies": (
"Further studies could explore larger members of the EfficientNet family, such as B4 or B5, to "
"quantify the point at which additional accuracy no longer justifies the increased inference "
"latency on mobile hardware, particularly as mobile processors continue to improve. Attention "
"mechanisms and vision transformer architectures, currently too computationally demanding for "
"reliable on-device inference, may also become viable candidates. Additionally, future studies "
"could investigate federated learning approaches that would allow the model to be continuously "
"improved using anonymised data from farmers' devices without compromising data privacy, "
"further enhancing the system's accuracy and relevance over time."),
})



PARAGRAPHS.update({
"Furthermore, by combining MobileNetV2 and EfficientNetB0 in a hybrid architecture": (
"Furthermore, by adopting EfficientNetB3 with a replaced, regularised classification head, the "
"system achieves a balance between computational efficiency and classification accuracy. "
"EfficientNetB3 delivers markedly higher accuracy than the smaller architectures commonly used "
"in this domain while remaining compact enough to quantise for smartphone deployment, making it "
"well-suited to real-time use in the field. Overall, the study advances agricultural "
"productivity and food security by providing a practical, intelligent decision-support tool for "
"cassava farmers (Ayalde et al., 2024; Snigdha et al., 2025)."),

"To evaluate the contribution of the hybrid architecture": (
"To evaluate the contribution of the compound-scaled architecture, the projected performance of "
"the proposed model was compared against alternative backbones trained under identical "
"conditions - MobileNetV2 and EfficientNetB0 - and against the architectures reported in two "
"related studies reviewed in Chapter Two: the VGG-16-based model of Shaik et al. (2024) and the "
"ResNet-based model of Snigdha et al. (2025). Figure 4.3 presents this comparison."),
})



PARAGRAPHS.update({
"As illustrated in Figure 4.3, the proposed hybrid model is projected to outperform": (
"As illustrated in Figure 4.3, the proposed model is projected to outperform each baseline "
"architecture. This is consistent with the central hypothesis of this study and with the "
"compound-scaling results of Tan and Le (2019), who reported monotonic accuracy gains from B0 "
"through B7 on ImageNet. The projected improvement over EfficientNetB0 (approximately 2 "
"percentage points) is attributable to the greater capacity and higher input resolution of B3, "
"while the projected improvement over MobileNetV2 (approximately 3.3 percentage points) "
"reflects the substantially larger representational capacity of the compound-scaled "
"architecture. The corresponding cost - a larger model and a higher per-image inference time - "
"is quantified in Table 4.2 against the 500 millisecond target set in Section 3.7."),
})


# Figures whose content changed with the architecture. The bytes of each media
# part are swapped in place, so the document's relationships and display
# extents are untouched.
FIGURE_SWAPS = {
    "diag_fig31.png": "diag_fig31.png",   # Figure 3.1 system architecture
    "diag_fig32.png": "diag_fig32.png",   # Figure 3.2 layer-by-layer
    "diag_fig33.png": "diag_fig33.png",   # Figure 3.3 workflow
    "diag_fig36.png": "diag_fig36.png",   # Figure 3.5 two-phase training
    "diag_fig_fusion.png": "diag_fig_fusion.png",  # Figure 2.2 compound scaling
    "diag_fig43.png": "diag_fig43.png",   # Figure 4.3 comparison
}


def set_paragraph_text(paragraph, text: str) -> None:
    """Replace a paragraph's text, keeping its style and first run's formatting."""
    if not paragraph.runs:
        paragraph.add_run(text)
        return
    paragraph.runs[0].text = text
    for run in paragraph.runs[1:]:
        run.text = ""


def rewrite_text(document) -> tuple[int, int]:
    paragraph_hits = 0
    phrase_hits = 0

    tables_paragraphs = [
        para
        for table in document.tables
        for row in table.rows
        for cell in row.cells
        for para in cell.paragraphs
    ]

    for paragraph in list(document.paragraphs) + tables_paragraphs:
        original = paragraph.text
        if not original.strip():
            continue

        # Full-paragraph replacement wins over phrase substitution.
        replaced = False
        for prefix, new_text in PARAGRAPHS.items():
            if original.strip().startswith(prefix):
                set_paragraph_text(paragraph, new_text)
                paragraph_hits += 1
                replaced = True
                break
        if replaced:
            continue

        updated = original
        for old, new in PHRASES:
            if old in updated:
                updated = updated.replace(old, new)
        if updated != original:
            set_paragraph_text(paragraph, updated)
            phrase_hits += 1

    return paragraph_hits, phrase_hits


def swap_figures(document, figures_dir: Path) -> int:
    swapped = 0
    for part in document.part.package.iter_parts():
        name = part.partname.split("/")[-1]
        if name in FIGURE_SWAPS:
            replacement = figures_dir / FIGURE_SWAPS[name]
            if replacement.exists():
                part._blob = replacement.read_bytes()
                swapped += 1
    return swapped


def main() -> None:
    shutil.copy(SRC, DST)
    document = docx.Document(str(DST))

    # Deliberately a single pass. Re-running phrase substitution over the
    # replacement paragraphs would corrupt them: they legitimately mention
    # "224 x 224" when contrasting B3 against the smaller backbones, and a
    # second pass rewrites that comparison into nonsense.
    paragraph_hits, phrase_hits = rewrite_text(document)

    swapped = swap_figures(document, FIGS)
    document.save(str(DST))

    print(f"paragraphs rewritten : {paragraph_hits}")
    print(f"phrase substitutions : {phrase_hits}")
    print(f"figures replaced     : {swapped}/{len(FIGURE_SWAPS)}")
    print(f"saved                : {DST}")


if __name__ == "__main__":
    main()

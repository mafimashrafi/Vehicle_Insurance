import sys
from typing import Tuple

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from src.exception import MyException
from src.logger import logging
from src.utils.main_utils import load_numpy_array_data, load_object, save_object
from src.entity.config_entity import ModelTrainerConfig
from src.entity.artifact_entity import DataTransformationArtifact, ModelTrainerArtifact, ClssificationMetricArtifact
from src.entity.estimator import MyModel

class ModelTrainer:
    def __init__(self, data_transformation_artifact: DataTransformationArtifact,
                 model_trainer_config: ModelTrainerConfig):
        """
        :param data_transformation_artifact: Output reference of data transformation artifact stage
        :param model_trainer_config: configuration of model trainer
        """

        self.data_transformation_artifact = data_transformation_artifact
        self.model_trainer_config = model_trainer_config

    def get_model_object_and_report(self, train: np.array, test: np.array) -> Tuple[object, object]:
        """
        method_name: get_model_object_and_report
        description: this method trains a random forest classifier on specified parameters

        Output: Returns metric artifact object and trained model object
        On_failure: Writes a exception log and then raises an exception
        """
        try:
            logging.info("Training Random Forest Classifier with specified parameters")

            x_train, y_train, x_test, y_test = train[:, :-1], train[:, -1], test[:, :-1], test[:, -1]
            logging.info("Train Test split done.")

            model = RandomForestClassifier(
                n_estimators= self.model_trainer_config._n_estimators,
                min_samples_split= self.model_trainer_config._min_samples_split,
                min_samples_leaf= self.model_trainer_config._min_samples_leaf,
                max_depth= self.model_trainer_config._max_depth,
                criterion= self.model_trainer_config._criterion,
                random_state= self.model_trainer_config._random_state
            )

            logging.info("Model training on......")
            model.fit(x_train, y_train)
            logging.info("Model training Successful.")

            #predicting
            y_pred = model.predict(x_test)
            accuracy = accuracy_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            precision = precision_score(y_test, y_pred)
            recall = recall_score(y_test, y_pred)
            logging.info(f"Accuracy Score: {accuracy}, f1_score: {f1}, precision_score: {precision}, recall_score: {recall}")

            metric_artifact = ClssificationMetricArtifact(f1_score= f1, precision_score= precision, recall_score= recall)
            return model, metric_artifact

        except Exception as e:
            raise MyException(e, sys) from e

    def initiate_model_trainer(self) -> ModelTrainerArtifact:
        """
        method_name: initiate_model_trainer
        description: this method initates model trainer

        Output: Returns model trainer artifact object
        On_failure: Writes a exception log and then raises an exception
        """
        try:
            logging.info("Initiating model trainer...")

            print("-----------------------------------------------------------------------------------------")
            print('Starting model training component')

            train_arr = load_numpy_array_data(file_path = self.data_transformation_artifact.transformed_train_file_path)
            test_arr = load_numpy_array_data(file_path = self.data_transformation_artifact.transformed_test_file_path)
            logging.info("Train test data loaded")

            trained_model, metric_artifact = self.get_model_object_and_report(train_arr, test_arr)
            logging.info("Model object and artifact object loaded")

            preprocessing_obj = load_object(file_path= self.data_transformation_artifact.transformed_object_file_path)
            logging.info("Preprocessing object loaded")

            if accuracy_score(train_arr[:, -1], trained_model.predict(train_arr[:, :-1])) < self.model_trainer_config.expected_accuracy:
                logging.info("No model found with accuracy above the base score")
                raise Exception("No model found with accuracy above the base score")

            logging.info("Saving new model with better performance than before")
            my_model = MyModel(preprocessing_object=preprocessing_obj, trained_model_object=trained_model)
            save_object(self.model_trainer_config.trained_model_file_path, my_model)
            logging.info("Saved final model object including both preprocessing object and trained model object")

            model_trainer_artifact = ModelTrainerArtifact(
                trained_model_file_path= self.model_trainer_config.trained_model_file_path,
                metric_artifact= metric_artifact,
            )

            logging.info(f"Model trainer artifact saved, model trainer artifact: {model_trainer_artifact}")
            return model_trainer_artifact

        except Exception as e:
            raise MyException(e, sys) from e

        
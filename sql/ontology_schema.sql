-- SQL Schema for Ontology
-- 1:n relationships are represented as attributes (JSON/Arrays or Foreign Keys depending on direction)
-- Based on analysis of ontology_base.json

CREATE TABLE task
    (
        task_id     VARCHAR(255) PRIMARY KEY,
        explanation TEXT,
        usecase     TEXT,
        achieved_by JSON -- 1:n relationship to Model represented as attribute (list of IDs)
    );

CREATE TABLE dataset
    (
        dataset_id                 VARCHAR(255) PRIMARY KEY,
        amount_of_attributes       INT,
        amount_of_rows             INT,
        date_of_recording          VARCHAR(255),
        domain                     VARCHAR(255),
        location_of_data_recording TEXT,
        explanation                TEXT,
        attributes                 JSON, -- 1:n relationship to Attribute represented as attribute (list of IDs)
        used_by                    JSON  -- 1:n relationship to Model represented as attribute (list of IDs)
    );

CREATE TABLE attribute
    (
        attribute_id          VARCHAR(255) PRIMARY KEY,
        min                   FLOAT,
        max                   FLOAT,
        mean                  FLOAT,
        std_dev               FLOAT,
        explanation           TEXT,
        dataset_id            VARCHAR(255), -- n:1 relationship to Dataset (standard attribute)
        used_by_preprocessing JSON,         -- n:m relationship
        used_to_train_models  JSON          -- n:m relationship
    );

CREATE TABLE model
    (
        model_id             VARCHAR(255) PRIMARY KEY,
        algorithm            VARCHAR(255),
        accuracy             FLOAT,
        precision            FLOAT,
        recall               FLOAT,
        f1_score             FLOAT,
        roc_auc_score        FLOAT,
        weights              JSON,
        training_information TEXT,
        confusion_matrix     JSON,
        explanation          TEXT,
        trained_with         VARCHAR(255), -- n:1 relationship to Dataset
        achieves             VARCHAR(255), -- n:1 relationship to Task
        is_explained_by      JSON,         -- 1:n relationship to GlobalInsight
        used_attributes      JSON          -- n:m relationship to Attribute
    );

CREATE TABLE run_configuration
    (
        run_info_id     INT,
        position        INT,
        parameter_name  VARCHAR(255),
        parameter_type  VARCHAR(255),
        parameter_value VARCHAR(255)
    );

CREATE TABLE run_info
    (
        run_info_id INT AUTO_INCREMENT PRIMARY KEY,
        model_id    VARCHAR(255),
        dataset_id  VARCHAR(255),
        accuracy    FLOAT,
        precision   FLOAT,
        recall      FLOAT,
        run_by      VARCHAR(255),
        run_at      TIMESTAMP,
        duration    INT
    );

CREATE TABLE processed_attribute
    (
        processed_attribute_id VARCHAR(255) PRIMARY KEY,
        explanation            TEXT,
        derived_from           VARCHAR(255) -- n:1 relationship to Attribute
    );

CREATE TABLE shap_value
    (
        shap_value_id   VARCHAR(255) PRIMARY KEY,
        feature         VARCHAR(255),
        mean_shap_value FLOAT,
        related_to      VARCHAR(255), -- n:1 relationship to Model
        explains        VARCHAR(255)  -- n:1 relationship to ProcessedAttribute
    );

CREATE TABLE preprocessing
    (
        preprocessing_id     VARCHAR(255) PRIMARY KEY,
        explanation          TEXT,
        normalization        TEXT,
        has_input_attributes JSON,        -- n:m relationship
        has_input_datasets   JSON,        -- n:m relationship
        done_for             VARCHAR(255) -- n:1 relationship to Model
    );

CREATE TABLE material
    (
        material_id VARCHAR(255) PRIMARY KEY,
        explanation TEXT,
        used_for    JSON -- 1:n relationship to Screw
    );

CREATE TABLE mechanical_component
    (
        mechanical_component_id VARCHAR(255) PRIMARY KEY,
        explanation             TEXT,
        includes                JSON -- 1:n relationship to Screw
    );

CREATE TABLE screw
    (
        screw_id     VARCHAR(255) PRIMARY KEY,
        explanation  TEXT,
        is_a         VARCHAR(255), -- n:1 relationship to Mechanical Component
        is_made_from VARCHAR(255)  -- n:1 relationship to Material
    );

CREATE TABLE test_case
    (
        test_case_id   VARCHAR(255) PRIMARY KEY,
        explanation    TEXT,
        implemented_by VARCHAR(255), -- n:1 relationship to Task
        based_on       VARCHAR(255)  -- n:1 relationship to Dataset
    );

CREATE TABLE robotarm
    (
        robotarm_id VARCHAR(255) PRIMARY KEY,
        explanation TEXT,
        has         JSON -- 1:n relationship to Gripper
    );

CREATE TABLE gripper
    (
        gripper_id  VARCHAR(255) PRIMARY KEY,
        explanation TEXT,
        part_of     VARCHAR(255) -- n:1 relationship to Robotarm
    );

CREATE TABLE global_insight
    (
        global_insight_id VARCHAR(255) PRIMARY KEY,
        explanation       TEXT,
        explains          VARCHAR(255), -- n:1 relationship to Model
        based_on          JSON          -- n:m relationship to Attribute
    );

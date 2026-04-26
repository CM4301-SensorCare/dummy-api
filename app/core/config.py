import os
import tomllib
import tomli_w
from abc import ABC, abstractmethod

from sensorhub.core.error import ValidationError, UnintendedLogicError

from typing import Any

import logging
logger: logging.Logger = logging.getLogger("config")


class ConfigValidationResult(object):

    def __init__(self, operation: str, is_success: bool, details: str | None = ""):
        self.operation = operation
        self.is_success = is_success
        self.details = details

    def get_error(self):
        if self.is_success:
            raise UnintendedLogicError("Tried to generate error for a successful config validation.")

        justification: str = "" if self.details is None else f" - {self.details}"
        return ValidationError(f"Config failed validation on '{self.operation}'{justification}")


class ConfigIO(ABC):

    def __init__(self, path: str, is_ephemeral: bool = False):
        self.path: str = path
        self.current_config: dict[str, Any] = self.build_default()
        self.is_ephemeral: bool = is_ephemeral

    @abstractmethod
    def build_default(self) -> dict[str, Any]:
        pass

    @abstractmethod
    def validate(self, config: dict[str, Any], operation: str) -> ConfigValidationResult:
        pass

    def load(self, create_if_missing: bool = True, operation: str = "load"):
        logger.info(f"Loading config from '{self.path}'...")

        if create_if_missing and not os.path.exists(self.path):
            new_cfg = self.build_default()
            self.save(new_cfg, operation = "save-default")

        with open(self.path, "rb") as file:
            config: dict[str, Any] = tomllib.load(file)

            validation: ConfigValidationResult = self.validate(config, operation)

            if not validation.is_success:
                raise validation.get_error()

            logger.info(f"Successfully loaded config from '{self.path}' !")
            self.current_config = config


    def save(self, config = None, operation: str = "save"):
        if config is None:
            config = self.current_config

        if self.is_ephemeral:
            logger.debug(f"Tried to save ephemeral config '{self.path}' - skipped!")
            return

        logger.info(f"Saving config to '{self.path}'...")

        validation: ConfigValidationResult = self.validate(config, operation)

        if not validation.is_success:
            raise validation.get_error()

        os.makedirs(os.path.dirname(self.path), exist_ok=True)

        with open(self.path, "wb") as file:
            tomli_w.dump(config, file)

        logger.info(f"Successfully saved config to '{self.path}'!")
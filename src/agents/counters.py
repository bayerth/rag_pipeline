from pathlib import Path
from typing import Dict, Any, List
import boto3
from smolagents import tool


def get_image_names(path: Path, ext: str = ".jpg") -> List[Path]:
    """
    Get all image files in the given path with the specified extension.
    """
    return list(path.glob(f"*{ext}"))


class CounterManagement:
    """
    Class for detecting counters in images using AWS Rekognition.
    """

    def __init__(self, profile_name: str = "pfull"):
        """
        Initialize the AWS Rekognition and SNS clients.
        """
        self.session = boto3.Session(profile_name=profile_name)
        self.client = self.session.client("rekognition")
        self.sns_client = self.session.client("sns")

    def post_to_sns(self, topic_arn: str, message: Dict[str, Any]) -> str:
        """
        Post a JSON message to an SNS topic.

        :param topic_arn: ARN of the SNS topic.
        :param message: Dict to be posted as JSON.
        :return: MessageId from SNS response.
        """
        import json
        response = self.sns_client.publish(
                TopicArn=topic_arn,
                Message=json.dumps(message),
                )
        return response.get("MessageId", "")

    def get_image_labels(
            self,
            image_path: Path,
            min_confidence: float = 50.0,
            ) -> Dict[str, Any]:
        """
        Use AWS Rekognition to detect labels for a local image file.

        :param image_path: Path to image file on disk.
        :param min_confidence: Minimum confidence (0–100) for labels to be returned.
        :return: Dict with keys:
                 - 'image': str, the image filename
                 - 'labels': List[Dict[str, Any]] with keys 'name' and 'confidence'
        """
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        with image_path.open("rb") as f:
            image_bytes = f.read()

        response = self.client.detect_labels(
                Image={"Bytes": image_bytes},
                MinConfidence=min_confidence,
                )

        labels: List[Dict[str, Any]] = [
                {
                        "name": label["Name"],
                        "confidence": float(label["Confidence"]),
                        }
                for label in response.get("Labels", [])
                ]

        return {
                "image": str(image_path),
                "labels": labels,
                }

    def get_labels_for_directory(
            self,
            dir_path: Path,
            ext: str = ".jpg",
            min_confidence: float = 50.0,
            ) -> Dict[str, Dict[str, Any]]:
        """
        Get Rekognition labels for all images in a directory.

        :param dir_path: Directory containing images.
        :param ext: File extension pattern (e.g. '.jpg').
        :param min_confidence: Minimum confidence for labels.
        :return: Dict keyed by image path (string) with values like:
                 { "image": <path>, "labels": [ { "name": ..., "confidence": ... }, ... ] }
        """
        if not dir_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {dir_path}")

        results: Dict[str, Dict[str, Any]] = {}

        for image_path in get_image_names(dir_path, ext=ext):
            labels_dict = self.get_image_labels(
                    image_path=image_path,
                    min_confidence=min_confidence,
                    )
            results[str(image_path)] = labels_dict

        return results


counter_detection = CounterManagement(profile_name="pfull")


@tool
def get_image_labels(image_path: str, min_confidence: float = 50.0) -> Dict[str, Any]:
    """
    Use AWS Rekognition to detect labels for a local image file.

    Args:
        image_path: Path to image file on disk.
        min_confidence: Minimum confidence (0–100) for labels to be returned.
    """
    return counter_detection.get_image_labels(
            image_path=Path(image_path),
            min_confidence=min_confidence,
            )


@tool
def get_labels_for_directory(
        dir_path: str,
        ext: str = ".jpg",
        min_confidence: float = 50.0,
        ) -> Dict[str, Dict[str, Any]]:
    """
    Get Rekognition labels for all images in a directory.

    Args:
        dir_path: Directory containing images.
        ext: File extension pattern (e.g. '.jpg').
        min_confidence: Minimum confidence for labels.
    """
    return counter_detection.get_labels_for_directory(
            dir_path=Path(dir_path),
            ext=ext,
            min_confidence=min_confidence,
            )


@tool
def post_to_sns(topic_arn: str, message: Dict[str, Any]) -> str:
    """
    Post a JSON message to an AWS SNS topic.

    Args:
        topic_arn: ARN of the SNS topic.
        message: The message dictionary to post as JSON.
    """
    return counter_detection.post_to_sns(topic_arn=topic_arn, message=message)

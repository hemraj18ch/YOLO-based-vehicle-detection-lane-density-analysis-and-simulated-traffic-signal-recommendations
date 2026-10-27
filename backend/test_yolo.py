from vehicle_detection import TEST_IMAGE_PATH, get_model


def main():
    """Manually display YOLO detections for the bundled test image."""
    # This is a manual visual check, not an automated unit test.
    model = get_model()

    # Run detection on our traffic image
    results = model(str(TEST_IMAGE_PATH))

    # Display the detection result
    for result in results:
        result.show()


if __name__ == "__main__":
    main()

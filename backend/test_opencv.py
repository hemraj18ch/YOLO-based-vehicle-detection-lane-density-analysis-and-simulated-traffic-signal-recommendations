import cv2


def main():
    """Print the installed OpenCV version as a manual environment check."""
    print("OpenCV version:", cv2.__version__)
    print("OpenCV is working!")


if __name__ == "__main__":
    main()

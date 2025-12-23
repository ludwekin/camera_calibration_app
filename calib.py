import cv2
import numpy as np
import glob

# --- SETTINGS -------------------------------------------------
# Board is 7x10 squares = 6x9 inner corners (cols, rows)
pattern_sizes = [(6, 9), (9, 6)]  # Try both orientations
square_size = 0.025         # real size of a square (e.g. 25mm -> 0.025m)
image_dir = "calib_images/*.jpg"
# --------------------------------------------------------------

objpoints = []  # 3D points in world coordinates
imgpoints = []  # 2D points in image plane
used_pattern_size = None

images = glob.glob(image_dir)
failed_images = []

for fname in images:
    img = cv2.imread(fname)
    if img is None:
        print(f"Could not load {fname}")
        continue

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Apply different preprocessing methods
    gray_adaptive = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                         cv2.THRESH_BINARY, 11, 2)
    # Equalize histogram for better contrast
    gray_eq = cv2.equalizeHist(gray)

    # Try both pattern sizes with different flags and preprocessing
    found = False
    corners = None
    pattern_size = None
    objp = None
    
    # Try different flag combinations
    flag_combinations = [
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE,
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK,
        cv2.CALIB_CB_ADAPTIVE_THRESH,
        cv2.CALIB_CB_NORMALIZE_IMAGE,
        0,  # No flags
    ]
    
    for pattern_size in pattern_sizes:
        for flags in flag_combinations:
            # Try with original grayscale
            found, corners = cv2.findChessboardCorners(gray, pattern_size, flags)
            if not found:
                # Try with equalized histogram
                found, corners = cv2.findChessboardCorners(gray_eq, pattern_size, flags)
            if not found:
                # Try with adaptive threshold
                found, corners = cv2.findChessboardCorners(gray_adaptive, pattern_size, flags)
            if found:
                # Prepare object points for this pattern size
                cols, rows = pattern_size
                objp = np.zeros((rows * cols, 3), np.float32)
                objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square_size
                used_pattern_size = pattern_size
                break
        if found:
            break
    
    if found:
        # Refine corner locations
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
                    30, 0.001)
        corners_subpix = cv2.cornerSubPix(
            gray, corners, (11, 11), (-1, -1), criteria
        )

        objpoints.append(objp)
        imgpoints.append(corners_subpix)

        # (Optional) draw and show
        cv2.drawChessboardCorners(img, pattern_size, corners_subpix, found)
        cv2.imshow('Corners', img)
        cv2.waitKey(200)
        print(f"Found chessboard in {fname} with pattern size {pattern_size}")
    else:
        print(f"Chessboard NOT found in {fname} (tried both orientations)")
        failed_images.append(fname)

cv2.destroyAllWindows()

# Calibrate
if len(objpoints) < 5:
    print("Not enough valid chessboard detections. Take more pictures / better angles.")
    exit(1)

print(f"\nUsing pattern size: {used_pattern_size} (cols, rows)")
print(f"Found {len(objpoints)} valid chessboard images")
if failed_images:
    print("Invalid / not found:", ", ".join(failed_images))

img = cv2.imread(images[0])
h, w = img.shape[:2]

ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
    objpoints, imgpoints, (w, h), None, None
)

print("RMS reprojection error:", ret)
print("Camera matrix:\n", camera_matrix)
print("Distortion coefficients:\n", dist_coeffs.ravel())

# Save calibration to OpenCV YAML for reuse
fs = cv2.FileStorage("calibration.yaml", cv2.FILE_STORAGE_WRITE)
fs.write("image_width", w)
fs.write("image_height", h)
fs.write("pattern_size_cols", used_pattern_size[0] if used_pattern_size else pattern_sizes[0][0])
fs.write("pattern_size_rows", used_pattern_size[1] if used_pattern_size else pattern_sizes[0][1])
fs.write("square_size_m", square_size)
fs.write("camera_matrix", camera_matrix)
fs.write("distortion_coefficients", dist_coeffs)
fs.write("reprojection_error", ret)
fs.release()
print("\nSaved calibration results to calibration.yaml")

# --- Example: undistort an image ---------------------------------
new_camera_mtx, roi = cv2.getOptimalNewCameraMatrix(
    camera_matrix, dist_coeffs, (w, h), 1, (w, h)
)

test_img = cv2.imread(images[0])
undistorted = cv2.undistort(test_img, camera_matrix, dist_coeffs, None, new_camera_mtx)

cv2.imshow("Original", test_img)
cv2.imshow("Undistorted", undistorted)
cv2.waitKey(0)
cv2.destroyAllWindows()

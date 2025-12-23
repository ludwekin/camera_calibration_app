# 相机标定工具 (Camera Calibration)

这是一个基于 OpenCV 的相机标定工具，使用棋盘格图像来计算相机的内参矩阵和畸变系数。

## 项目功能

- 自动检测棋盘格角点（支持多种图像预处理方法）
- 计算相机内参矩阵（camera matrix）
- 计算畸变系数（distortion coefficients）
- 输出标定结果到 YAML 文件，便于后续使用
- 自动适配图像分辨率（无需手动设置）

## 依赖要求

- Python >= 3.14
- numpy >= 2.3.5
- opencv-python >= 4.11.0.86

## 安装依赖

```bash
# 使用 uv（推荐）
uv sync

# 或使用 pip
pip install numpy opencv-python
```

## 使用方法

### 1. 准备标定图像

- 将棋盘格标定图像放在 `calib_images/` 目录下
- 图像格式：`.jpg` 或 `.png`
- 建议至少准备 10-20 张不同角度、不同位置的棋盘格图像
- 棋盘格规格：7×10 方格（对应 6×9 内角点）

### 2. 配置参数（可选）

编辑 `calib.py` 文件中的设置部分：

```python
# 棋盘格内角点数（列数，行数）- 支持两种方向
pattern_sizes = [(6, 9), (9, 6)]

# 棋盘格方格的实际尺寸（单位：米）
square_size = 0.025  # 例如：25mm = 0.025m

# 图像目录路径
image_dir = "calib_images/*.jpg"
```

### 3. 运行标定

```bash
cd data
python3 calib.py
```

### 4. 查看结果

标定完成后会：
- 在终端显示标定参数和重投影误差
- 显示检测到的角点图像（如果有图形界面）
- 显示原始图像和校正后的图像对比
- 自动保存结果到 `calibration.yaml`

## 输出文件说明

### calibration.yaml

标定结果保存在 `calibration.yaml` 文件中，包含以下信息：

- `image_width`: 图像宽度（像素）
- `image_height`: 图像高度（像素）
- `pattern_size_cols`: 棋盘格列数（内角点）
- `pattern_size_rows`: 棋盘格行数（内角点）
- `square_size_m`: 方格实际尺寸（米）
- `camera_matrix`: 相机内参矩阵（3×3）
- `distortion_coefficients`: 畸变系数（5个参数）
- `reprojection_error`: 重投影误差（像素）

### 示例输出

```
RMS reprojection error: 2.64 像素
Camera matrix:
 [[858.43   0.    320.42]
 [  0.    860.94  252.45]
 [  0.      0.      1.  ]]
```

## 参数说明

### 重投影误差 (Reprojection Error)

- 衡量标定精度的指标，单位：像素
- 越小越好，通常 < 1.0 像素为优秀，< 2.0 像素为良好
- 如果误差较大，建议：
  - 增加标定图像数量（至少 15-20 张）
  - 确保图像清晰，棋盘格完整可见
  - 覆盖不同的角度和位置

### 相机内参矩阵

```
[[fx  0  cx]
 [ 0 fy  cy]
 [ 0  0   1]]
```

- `fx, fy`: 焦距（像素单位）
- `cx, cy`: 主点坐标（图像中心附近）

### 畸变系数

5 个参数用于校正径向畸变和切向畸变：
- `k1, k2`: 径向畸变系数
- `p1, p2`: 切向畸变系数
- `k3`: 高阶径向畸变系数（可选）

## 注意事项

1. **图像分辨率**：代码会自动从图像读取分辨率，无需手动设置。当前支持 640×480 分辨率。

2. **棋盘格方向**：代码会自动尝试两种方向（6×9 和 9×6），选择检测成功的方向。

3. **图像质量**：
   - 确保棋盘格清晰可见
   - 避免模糊、过曝或欠曝
   - 棋盘格应完整出现在图像中

4. **标定图像要求**：
   - 至少需要 5 张有效图像（建议 15-20 张）
   - 覆盖不同的角度和位置
   - 包含图像的不同区域（中心、边缘等）

5. **图形界面**：如果运行环境没有图形界面，`cv2.imshow()` 可能会报错，但不影响标定结果的保存。

## 使用标定结果

在其他项目中使用标定结果：

```python
import cv2

# 读取标定文件
fs = cv2.FileStorage("calibration.yaml", cv2.FILE_STORAGE_READ)
camera_matrix = fs.getNode("camera_matrix").mat()
dist_coeffs = fs.getNode("distortion_coefficients").mat()
fs.release()

# 校正图像畸变
undistorted = cv2.undistort(image, camera_matrix, dist_coeffs)
```

## 故障排除

- **找不到棋盘格**：检查图像路径、格式是否正确，棋盘格是否清晰可见
- **标定失败**：确保至少有 5 张图像成功检测到棋盘格
- **误差过大**：增加标定图像数量，改善图像质量，确保覆盖不同角度

## 补充

程序运行后，展示的对比图，就是给你们看一下opencv去畸变的效果，然后由此判断的这个程序以及输出的矫正文件的效果。

去畸变的展示图，代表几何关系已经被“拉直”了，去畸变后，成像模型就是严格的针孔模型，这也就意味着，ArUco 的四个角点共面关系更准。这张图的效果就是“算法真实视角”。


## 解答疑问

1. 这个标定代码通用吗？

是通用的，可以用于：

USB / UVC 摄像头。

工业相机（只要能导出 jpg / png）。

仿真相机（Gazebo / AirSim 导出的图）。

单目相机（non-fisheye）。

而且做了棋盘方向自适应。细节方面也做了直方图均衡，自适应阈值，多 flag 组合尝试等等。最终输出的是 OpenCV 标准模型。

```
camera_matrix (K)
dist_coeffs (k1 k2 p1 p2 k3 …)
```

如果最终展示图看着和原图差不多，这是“正常工业相机”的典型表现。

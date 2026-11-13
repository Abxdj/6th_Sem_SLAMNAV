# slamnav-noetic: ROS Noetic (Ubuntu 20.04, CPU only) for ORB-SLAM3 + harness on the Jetson Orin Nano.
FROM ros:noetic-ros-base
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake git pkg-config \
      libeigen3-dev libboost-all-dev libssl-dev \
      libglew-dev libepoxy-dev libgl1-mesa-dev \
      ros-noetic-cv-bridge ros-noetic-image-transport libopencv-dev \
      python3-numpy python3-psutil tmux \
    && rm -rf /var/lib/apt/lists/*
# Pangolin v0.6 (the version ORB-SLAM3 builds against)
RUN git clone --depth 1 --branch v0.6 https://github.com/stevenlovegrove/Pangolin.git /opt/Pangolin \
    && cmake -S /opt/Pangolin -B /opt/Pangolin/build -DCMAKE_BUILD_TYPE=Release \
         -DBUILD_EXAMPLES=OFF -DBUILD_TESTS=OFF -DBUILD_PANGOLIN_PYTHON=OFF \
    && make -C /opt/Pangolin/build -j2 && make -C /opt/Pangolin/build install && ldconfig
# --- Option A (owner-approved 2026-11-11): OpenCV 4.4.0 from source in /usr/local + cv_bridge rebuilt, as on the laptop.
# Laptop: ~/opencv @ c3bb57afea (4.4.0), Release, no contrib, GTK3, TBB 2020.1, IPP (x86 only), Eigen, no Lapack, python3.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libgtk-3-dev libtbb-dev libjpeg-dev libpng-dev libtiff-dev libopenjp2-7-dev \
      python3-dev xvfb \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch 4.4.0 https://github.com/opencv/opencv.git /opt/opencv \
    && cmake -S /opt/opencv -B /opt/opencv/build \
         -DCMAKE_BUILD_TYPE=RELEASE -DCMAKE_INSTALL_PREFIX=/usr/local -DBUILD_SHARED_LIBS=ON \
         -DBUILD_LIST=core,imgproc,imgcodecs,videoio,highgui,features2d,flann,calib3d,python3 \
         -DBUILD_opencv_python3=ON -DPYTHON3_EXECUTABLE=/usr/bin/python3 \
         -DWITH_GTK=ON -DWITH_GTK_2_X=OFF -DWITH_TBB=ON -DWITH_EIGEN=ON -DWITH_LAPACK=ON \
         -DWITH_IPP=OFF -DWITH_CUDA=OFF -DWITH_FFMPEG=OFF -DWITH_OPENMP=OFF -DENABLE_FAST_MATH=OFF \
         -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_DOCS=OFF \
    && make -C /opt/opencv/build -j2 && make -C /opt/opencv/build install && ldconfig \
    && rm -rf /opt/opencv/build
# cv_bridge: ros-perception/vision_opencv noetic @ cfabf72 (laptop ~/cv_bridge_ws), Release, catkin_make, against /usr/local 4.4
RUN mkdir -p /opt/cv_bridge_ws/src && cd /opt/cv_bridge_ws/src \
    && git clone -q -b noetic https://github.com/ros-perception/vision_opencv.git && cd vision_opencv && git checkout -q cfabf72 \
    && cd /opt/cv_bridge_ws && /bin/bash -c "source /opt/ros/noetic/setup.bash && catkin_make -j2 -DCMAKE_BUILD_TYPE=Release -DOpenCV_DIR=/usr/local/lib/cmake/opencv4 --pkg cv_bridge"
# ROS example manifest.xml (Mono, Mono_noviewer) depends on tf; ros-base lacks it (laptop: ros-noetic-tf 1.13.4-1focal.20250520)
RUN apt-get update && apt-get install -y --no-install-recommends ros-noetic-tf && rm -rf /var/lib/apt/lists/*
ENV ROS_IP=127.0.0.1 ROS_MASTER_URI=http://127.0.0.1:11311
RUN echo 'source /opt/ros/noetic/setup.bash; source /opt/cv_bridge_ws/devel/setup.bash' >> /root/.bashrc
WORKDIR /work

cmake_minimum_required(VERSION 3.8)
project(grid_planner)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()
if (NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(nav2_core REQUIRED)
find_package(nav2_costmap_2d REQUIRED)
find_package(nav2_util REQUIRED)
find_package(pluginlib REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(tf2_ros REQUIRED)

# 1. 플러그인 라이브러리 만들기 (SHARED = 실행할 때 불러오는 .so 파일)
#    빈칸 ①: 라이브러리 이름 (planner_plugin.xml의 library path와 같게)
#    빈칸 ②: 빌드할 .cpp 파일 경로 (패키지 폴더 기준)
add_library(grid_planner SHARED src/straight_line_planner.cpp)

# 2. 헤더 위치 알려 주기 (빌드할 때는 include/, 설치 후에는 install/.../include)
target_include_directories(grid_planner PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)

# 3. 이 라이브러리가 쓰는 패키지들 연결 (위 find_package와 같은 목록)
ament_target_dependencies(grid_planner
  rclcpp rclcpp_lifecycle nav2_core nav2_costmap_2d nav2_util pluginlib nav_msgs geometry_msgs tf2_ros)

# 4. "nav2_core의 플러그인 목록에 planner_plugin.xml을 추가" (pluginlib가 이걸 보고 클래스를 찾음)
pluginlib_export_plugin_description_file(nav2_core planner_plugin.xml)

# 5. 설치: .so 파일과 헤더를 install/ 폴더로
install(TARGETS grid_planner
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin)
install(DIRECTORY include/ DESTINATION include/)

ament_export_include_directories(include)
ament_export_libraries(grid_planner)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()

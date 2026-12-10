cmake_minimum_required(VERSION 3.8)
project(cpp_practice)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(example_interfaces REQUIRED)
find_package(rclcpp_action REQUIRED)

add_executable(talker src/talker.cpp)
add_executable(listener src/listener.cpp)
add_executable(map_counter src/map_counter.cpp)
add_executable(add_server src/add_server.cpp)
add_executable(fib_server src/fib_server.cpp)
target_include_directories(talker PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include/${PROJECT_NAME}>)
target_compile_features(talker PUBLIC c_std_99 cxx_std_17)  # Require C99 and C++17
ament_target_dependencies(
  talker
  "rclcpp"
  "std_msgs"
)
ament_target_dependencies(
  listener
  "rclcpp"
  "std_msgs"
)
ament_target_dependencies(
  map_counter
  "rclcpp"
  "nav_msgs"
)
ament_target_dependencies(
  add_server
  "rclcpp"
  "example_interfaces"
)
ament_target_dependencies(
  fib_server
  "rclcpp"
  "rclcpp_action"
  "example_interfaces"
)
install(TARGETS talker listener map_counter add_server fib_server
  DESTINATION lib/${PROJECT_NAME})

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

cmake_minimum_required(VERSION 3.21)
project(obsbot-linx-buddy LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Qt6 REQUIRED COMPONENTS Core Gui Network Qml Quick QuickControls2 DBus Test)

# Everything but main.cpp, shared by the app and the tests, so each source
# compiles once and a new file in src/ needs no line here.
file(GLOB obsbot-linx-buddy_sources CONFIGURE_DEPENDS src/*.cpp src/*.h)
list(REMOVE_ITEM obsbot-linx-buddy_sources ${CMAKE_SOURCE_DIR}/src/main.cpp)
add_library(obsbot-linx-buddy_core STATIC ${obsbot-linx-buddy_sources})
target_include_directories(obsbot-linx-buddy_core PUBLIC src)
target_link_libraries(obsbot-linx-buddy_core PUBLIC
  Qt6::Core Qt6::Gui Qt6::Network Qt6::Qml Qt6::Quick Qt6::QuickControls2 Qt6::DBus)
target_compile_options(obsbot-linx-buddy_core PUBLIC -Wall -Wextra)

add_executable(obsbot-linx-buddy src/main.cpp src/resources.qrc)
target_link_libraries(obsbot-linx-buddy PRIVATE obsbot-linx-buddy_core)

# The tests load the real Main.qml, so they carry the resources too.
enable_testing()
add_executable(obsbot-linx-buddy_tests tests/obsbot-linx-buddy_tests.cpp src/resources.qrc)
target_link_libraries(obsbot-linx-buddy_tests PRIVATE obsbot-linx-buddy_core Qt6::Test)
add_test(NAME obsbot-linx-buddy_tests COMMAND obsbot-linx-buddy_tests)
set_tests_properties(obsbot-linx-buddy_tests PROPERTIES ENVIRONMENT QT_QPA_PLATFORM=offscreen)

# `cmake --install build --prefix ~/.local` puts the app in the launcher
# before it is packaged; a package installs the same files under /usr.
include(GNUInstallDirs)
install(TARGETS obsbot-linx-buddy RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(FILES share/obsbot-linx-buddy.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)
install(FILES share/obsbot-linx-buddy.svg DESTINATION ${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps)
install(FILES LICENSE DESTINATION ${CMAKE_INSTALL_DATADIR}/licenses/obsbot-linx-buddy)

file(RELATIVE_PATH OBSBOT_HELPER_DIR "${CMAKE_INSTALL_FULL_BINDIR}" "${CMAKE_INSTALL_FULL_LIBEXECDIR}/obsbot-linx-buddy")
target_compile_definitions(obsbot-linx-buddy_core PRIVATE OBSBOT_HELPER_DIR="${OBSBOT_HELPER_DIR}")
configure_file(camera_mcp.py camera_mcp.py COPYONLY)
configure_file(tiny_se.py tiny_se.py COPYONLY)
install(FILES camera_mcp.py tiny_se.py DESTINATION ${CMAKE_INSTALL_LIBEXECDIR}/obsbot-linx-buddy)

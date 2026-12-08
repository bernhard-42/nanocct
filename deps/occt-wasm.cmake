# Emscripten-only CMake adjustments for unmodified OCCT 8.0.2 (passed via CMAKE_PROJECT_INCLUDE).
# Keeps deps/occt-src untouched (Build.md: no dependency is modified; mirrors deps/occt-windows-exports.cmake).
#
# CMAKE_PROJECT_INCLUDE runs after every project() call:
#   1. In each toolkit project (after top-level occt_defs_flags.cmake ran), strip `-fexceptions` from
#      CMAKE_C_FLAGS / CMAKE_CXX_FLAGS so it does not conflict with Pyodide's `-fwasm-exceptions`
#      (in Emscripten 5.0.3 `-fexceptions` selects legacy JS exception handling).
#   2. Deferred at the end of the top-level OCCT directory, remove `-lpthread` / `-lrt` (PEP 783 forbids
#      pthreads) from toolkit link lines so Emscripten does not pull in pthread stubs.

if(NOT PROJECT_NAME STREQUAL "OCCT")
  string(REPLACE "-fexceptions" "" CMAKE_C_FLAGS "${CMAKE_C_FLAGS}")
  string(REPLACE "-fexceptions" "" CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS}")
endif()

if(PROJECT_NAME STREQUAL "OCCT" AND NOT _NANOCCT_OCCT_WASM_DEFERRED)
  set(_NANOCCT_OCCT_WASM_DEFERRED TRUE)

  function(_nanocct_occt_wasm_fix_targets)
    # Strip pthread / rt from CSF_ThreadLibs on all created OCCT targets
    get_property(_subdirs DIRECTORY "${CMAKE_SOURCE_DIR}" PROPERTY SUBDIRECTORIES)
    set(_all_dirs "${CMAKE_SOURCE_DIR}" ${_subdirs})
    set(_seen "")
    while(_all_dirs)
      list(POP_FRONT _all_dirs _dir)
      if(_dir IN_LIST _seen)
        continue()
      endif()
      list(APPEND _seen "${_dir}")
      get_property(_children DIRECTORY "${_dir}" PROPERTY SUBDIRECTORIES)
      if(_children)
        list(APPEND _all_dirs ${_children})
      endif()
      get_property(_targets DIRECTORY "${_dir}" PROPERTY BUILDSYSTEM_TARGETS)
      foreach(_t IN LISTS _targets)
        get_target_property(_libs "${_t}" LINK_LIBRARIES)
        if(_libs)
          list(REMOVE_ITEM _libs "pthread" "rt")
          list(REMOVE_DUPLICATES _libs)
          set_target_properties("${_t}" PROPERTIES LINK_LIBRARIES "${_libs}")
        endif()
        get_target_property(_ilobs "${_t}" INTERFACE_LINK_LIBRARIES)
        if(_ilobs)
          list(REMOVE_ITEM _ilobs "pthread" "rt")
          list(REMOVE_DUPLICATES _ilobs)
          set_target_properties("${_t}" PROPERTIES INTERFACE_LINK_LIBRARIES "${_ilobs}")
        endif()
      endforeach()
    endwhile()
  endfunction()

  cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL _nanocct_occt_wasm_fix_targets)
endif()

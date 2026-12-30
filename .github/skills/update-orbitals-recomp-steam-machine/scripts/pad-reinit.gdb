set pagination off
set confirm off
handle all nostop noprint pass
sharedlibrary libSDL2
set breakpoint pending off
tbreak SDL_GameControllerUpdate
continue
call ((void(*)(unsigned))SDL_QuitSubSystem)(0x2000)
set $sdl_status = ((int(*)(unsigned))SDL_InitSubSystem)(0x2000)
shell sleep 1
detach
if $sdl_status != 0
  printf "SDL_InitSubSystem failed: %d\n", $sdl_status
  quit 1
end
quit

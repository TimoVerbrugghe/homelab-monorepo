{ config, lib, pkgs, ... }:

{
  # List packages installed in system profile. To search by name, run:
  # $ nix-env -qaP | grep wget

  # WARNING: Less stable on MacOS than homebrew
  environment.systemPackages = with pkgs; [ 
    ansible
    azure-cli
    cmatrix
    direnv
    eza
    fastfetch
    fzf
    gh # GitHub CLI
    git
    iperf
    jq
    kubectl
    kubernetes-helm
    kustomize
    minikube
    nano
    nmap
    powershell
    sshpass
    talosctl
    socat
    uv
    vim
    yamllint
    zoxide
  ];
  
  # Create /etc/zshrc that loads the nix-darwin environment.
  # this is required if you want to use darwin's default shell - zsh
  programs.zsh.enable = true;
  programs.tmux.enable = true;

  ## Homebrew packages
  # For packages mentioned below to be installed, you need to FIRST install the following
  # xcode Command Line Tools: xcode-select --install
  # + Agreeing to the xcode license agreement: sudo xcodebuild -license accept
  # ANY Mac App: you NEED to have purchased or downloaded the app before from the app store, this INCLUDES free apps as well!
  homebrew = {
    enable = true;

    # Install mas cli to get Mac App Store IDs for masApps
    brews = [
      "bat"
      "baobab"
      "bitwarden-cli"
      "ffmpeg"
      "go"
      "markdownlint-cli"
      "mas"
      "openjdk@17"
      "shellcheck"
      "unar"
      "whisper-cpp"
    ];
    casks = [
      # "tailscale" -> THIS CAUSES SEVERAL DISCONNECT ISSUES WHEN YOU INSTALL THIS PACKAGE THROUGH NIX, DO NOT INSTALL THROUGH THIS WAY (either install via the mac app store or manually download from tailscale website)
      # "sony-ps-remote-play" - This still needs rosetta 
      "android-commandlinetools"
      "vlc"
      "microsoft-edge"
      "intune-company-portal"
      "bettertouchtool"
      "jabra-direct"
      "microsoft-teams" # Weird certificate issues when installing Teams via nixpkgs
      "handbrake-app"
      "visual-studio-code"
      "spotify"
      "google-chrome"
      "monitorcontrol"
      "moonlight"
    ];
    masApps = {
      "Xcode" = 497799835;
      "Windows App" = 1295203466;
      "Microsoft Word" = 462054704;
      "Microsoft Excel" = 462058435;
      "Microsoft PowerPoint" = 462062816;
      "Microsoft Outlook" = 985367838;
      "Microsoft OneNote" = 784801555;
      "Microsoft OneDrive" = 823766827;
      "Microsoft To Do" = 1274495053;
      "Home Assistant" = 1099568401;
      "Microsoft Copilot" = 6738511300;
      "Whatsapp" = 310633997;
      "Bitwarden"= 1352778147;
      "Tailscale" = 1475387142;
      "LocalSend" = 1661733229;
      "Hidden Bar" = 1452453066;

      # Mas does not support iOS/iPadOS apps, so these will not work
      # "Plexamp" = 1500797510;
      # "Pushover" = 506088175;
    };

    # Remove any casks that are not defined in this nix config
    onActivation.cleanup = "zap";
    onActivation.autoUpdate = true;
    onActivation.upgrade = true;

  };

}

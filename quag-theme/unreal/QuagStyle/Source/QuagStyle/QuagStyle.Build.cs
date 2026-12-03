using System.IO;
using UnrealBuildTool;

public class QuagStyle : ModuleRules
{
	public QuagStyle(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Slate",
			"SlateCore",
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"Projects", // IPluginManager, to find Resources/
		});

		// libquag, the shared C core (formats, palette, status rules, game helpers), compiled into this module:
		// Public/quag.h and Private/libquag/*.c, put there by APP-UI's tools/unreal-plugin.sh (the release zip has them).
		// UBT builds .c files as C, without the PCH. Other modules call the core through this module's library.
		if (!File.Exists(Path.Combine(ModuleDirectory, "Public", "quag.h")))
		{
			throw new BuildException("QuagStyle: Public/quag.h is missing. Use the release zip, or run tools/unreal-plugin.sh --in-place in APP-UI.");
		}
		PrivateIncludePaths.Add(Path.Combine(ModuleDirectory, "Private", "libquag"));
		if (Target.LinkType != TargetLinkType.Monolithic)
		{
			PublicDefinitions.Add("QUAG_SHARED=1");   // dllimport / visibility for the modules that use it
			PrivateDefinitions.Add("QUAG_BUILDING=1"); // dllexport here
		}
	}
}

namespace CloudQuest
{
    /// <summary>The stages of a tropical cyclone in World 4, in order: 4-1 walks through the first four, 4-2 is after the storm.</summary>
    public enum StormStage
    {
        LowPressureArea,
        TropicalDepression,
        TropicalStorm,
        Typhoon,
        AfterTheStorm
    }

    /// <summary>
    /// What each storm stage is called, which warning signal goes with it,
    /// and how hard it hits: how dark the sky gets, how much of the screen
    /// gets rain, and how hard the wind pushes the player back.
    /// The words come from the run-through.
    /// </summary>
    public static class StormScience
    {
        public static string Name(StormStage stage)
        {
            switch (stage)
            {
                case StormStage.LowPressureArea: return "Low-Pressure Area";
                case StormStage.TropicalDepression: return "Tropical Depression";
                case StormStage.TropicalStorm: return "Tropical Storm";
                case StormStage.Typhoon: return "Typhoon";
                default: return "After the storm";
            }
        }

        public static string Signal(StormStage stage)
        {
            switch (stage)
            {
                case StormStage.LowPressureArea: return "No signal";
                case StormStage.TropicalDepression: return "Signal No. 1";
                case StormStage.TropicalStorm: return "Signal No. 2";
                case StormStage.Typhoon: return "Signal No. 4";
                default: return "Signals lifted";
            }
        }

        /// <summary>0 is a clear sky, 1 is black.</summary>
        public static float Darkness(StormStage stage)
        {
            switch (stage)
            {
                case StormStage.TropicalDepression: return 0.3f;
                case StormStage.TropicalStorm: return 0.55f;
                case StormStage.Typhoon: return 0.8f;
                default: return 0f;
            }
        }

        /// <summary>How much of the full rain effect falls on screen, 0 to 1.</summary>
        public static float RainShare(StormStage stage)
        {
            switch (stage)
            {
                case StormStage.TropicalStorm: return 0.5f;
                case StormStage.Typhoon: return 1f;
                default: return 0f;
            }
        }

        /// <summary>
        /// How fast the wind pushes the player back, in units per second.
        /// The player walks at 5, so the typhoon (6.5) stops them on the open
        /// coast; inland (not exposed) the typhoon cannot reach them.
        /// </summary>
        public static float WindPush(StormStage stage, bool exposed)
        {
            switch (stage)
            {
                case StormStage.TropicalDepression: return 1.5f;
                case StormStage.TropicalStorm: return 3f;
                case StormStage.Typhoon: return exposed ? 6.5f : 0f;
                default: return 0f;
            }
        }
    }
}

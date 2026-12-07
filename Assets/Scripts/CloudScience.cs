namespace CloudQuest
{
    /// <summary>
    /// The cloud types the learner works with. The numbers are what scenes
    /// and prefabs store, so new types go on the end rather than in between.
    /// </summary>
    public enum CloudType
    {
        Cirrus,
        Cumulus,
        Stratus,
        Nimbus,
        Cumulonimbus
    }

    /// <summary>What falls from a cloud, if anything.</summary>
    public enum Precipitation
    {
        None,
        Drizzle,
        Heavy
    }

    /// <summary>
    /// The two kinds of glowing cloud spot a level is built from. White spots
    /// are low in the sky and blue spots are high, so a cloud can only form at
    /// the height it belongs to.
    /// </summary>
    public enum SpotKind
    {
        Low,
        High
    }

    /// <summary>
    /// The rules of the game world: which cloud forms where, what it does, and
    /// the fact shown for it. Deliberately free of UnityEngine so the rules can
    /// be read, and tested, on their own.
    /// </summary>
    public static class CloudScience
    {
        /// <summary>Number keys 1 to 5, in this order.</summary>
        private static readonly CloudType[] KeyOrder =
        {
            CloudType.Cumulus,      // 1
            CloudType.Stratus,      // 2
            CloudType.Cirrus,       // 3
            CloudType.Nimbus,       // 4
            CloudType.Cumulonimbus  // 5
        };

        public static int KeyCount { get { return KeyOrder.Length; } }

        /// <summary>The cloud on a number key, counting from 1.</summary>
        public static CloudType ForKey(int key)
        {
            if (key < 1) key = 1;
            if (key > KeyOrder.Length) key = KeyOrder.Length;
            return KeyOrder[key - 1];
        }

        /// <summary>The number key that picks a cloud.</summary>
        public static int KeyOf(CloudType type)
        {
            for (int i = 0; i < KeyOrder.Length; i++)
            {
                if (KeyOrder[i] == type)
                {
                    return i + 1;
                }
            }

            return 0;
        }

        // ------------------------------------------------------------------
        // Where a cloud forms
        // ------------------------------------------------------------------

        /// <summary>
        /// Whether a cloud can be formed straight onto an empty spot. Cirrus
        /// belongs high in the sky, so only blue spots take it; the low clouds
        /// take white spots. A cumulonimbus never forms on its own: it has to
        /// grow out of a cumulus.
        /// </summary>
        public static bool CanFormAt(CloudType type, SpotKind spot)
        {
            switch (type)
            {
                case CloudType.Cirrus:       return spot == SpotKind.High;
                case CloudType.Cumulus:      return spot == SpotKind.Low;
                case CloudType.Stratus:      return spot == SpotKind.Low;
                case CloudType.Nimbus:       return spot == SpotKind.Low;
                default:                     return false;
            }
        }

        /// <summary>
        /// Whether the cloud on a spot can be changed into another. Any cloud
        /// that could form on the spot is allowed, and a cumulonimbus is made
        /// only by changing a cumulus.
        /// </summary>
        public static bool CanChange(CloudType from, CloudType to, SpotKind spot)
        {
            if (from == to)
            {
                return false;
            }

            if (to == CloudType.Cumulonimbus)
            {
                return from == CloudType.Cumulus;
            }

            return CanFormAt(to, spot);
        }

        /// <summary>
        /// The line shown when a form or change is refused, so a wrong click
        /// teaches the rule instead of simply doing nothing.
        /// </summary>
        public static string WhyNot(CloudType wanted, SpotKind spot, bool spotHasCloud, CloudType current)
        {
            if (spotHasCloud && wanted == current)
            {
                return "That is already a " + DisplayName(wanted) + " cloud.";
            }

            if (wanted == CloudType.Cumulonimbus)
            {
                return "Cumulonimbus grows out of a cumulus. Click a cumulus to change it.";
            }

            if (wanted == CloudType.Cirrus)
            {
                return "Cirrus forms only at blue (high) spots.";
            }

            return DisplayName(wanted) + " forms only at white (low) spots.";
        }

        // ------------------------------------------------------------------
        // What a cloud does in the game
        // ------------------------------------------------------------------

        public static Precipitation PrecipitationOf(CloudType type)
        {
            switch (type)
            {
                case CloudType.Stratus: return Precipitation.Drizzle;
                case CloudType.Nimbus:  return Precipitation.Heavy;
                default:                return Precipitation.None;
            }
        }

        /// <summary>Water level a cloud adds per second, in world units.</summary>
        public static float RainfallRate(CloudType type)
        {
            switch (PrecipitationOf(type))
            {
                case Precipitation.Drizzle: return 0.15f;
                case Precipitation.Heavy:   return 0.90f;
                default:                    return 0f;
            }
        }

        /// <summary>
        /// Only heavy rain carries enough energy to wear rock down and wash
        /// loose soil away.
        /// </summary>
        public static bool Erodes(CloudType type)
        {
            return PrecipitationOf(type) == Precipitation.Heavy;
        }

        /// <summary>Whether the player can stand on the cloud.</summary>
        public static bool IsSolid(CloudType type)
        {
            return type != CloudType.Nimbus;
        }

        /// <summary>
        /// Jump speed multiplier for a jump made from this cloud. Height grows
        /// with the square of speed, so 1.35 gives a jump about 1.8 times as
        /// high.
        /// </summary>
        public static float JumpBoost(CloudType type)
        {
            return type == CloudType.Cirrus ? 1.35f : 1f;
        }

        /// <summary>The cloud that grows tall and carries the player up.</summary>
        public static bool Lifts(CloudType type)
        {
            return type == CloudType.Cumulonimbus;
        }

        // ------------------------------------------------------------------
        // Words on screen
        // ------------------------------------------------------------------

        public static string DisplayName(CloudType type)
        {
            return type.ToString();
        }

        /// <summary>What the cloud does in the game, in one short line.</summary>
        public static string Effect(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cumulus:      return "Solid puffy platform.";
                case CloudType.Stratus:      return "Flat bridge across the whole spot. Its drizzle raises water.";
                case CloudType.Cirrus:       return "Thin platform. Jump from it to go much higher.";
                case CloudType.Nimbus:       return "Heavy rain: wears down rock, washes loose soil away, raises water.";
                case CloudType.Cumulonimbus: return "Change a cumulus into it. It grows tall and lifts you up.";
                default:                     return string.Empty;
            }
        }

        /// <summary>The science fact for a cloud, in Grade 4 wording.</summary>
        public static string Fact(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cumulus:
                    return "Cumulus: puffy, cotton-like clouds. They usually mean good weather.";
                case CloudType.Stratus:
                    return "Stratus: flat, gray clouds that cover the sky like a blanket. They can bring light drizzle.";
                case CloudType.Cirrus:
                    return "Cirrus: thin, wispy clouds high in the sky. They are made of tiny pieces of ice.";
                case CloudType.Nimbus:
                    return "Nimbus: dark gray rain clouds. They bring rain that can last a long time.";
                case CloudType.Cumulonimbus:
                    return "Cumulonimbus: very tall storm clouds. They bring thunder, lightning and heavy rain.";
                default:
                    return string.Empty;
            }
        }
    }
}

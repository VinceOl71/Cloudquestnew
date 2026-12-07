using System.Collections.Generic;

namespace CloudQuest
{
    /// <summary>A level's place in the game, written World-Level, as in 2-1.</summary>
    [System.Serializable]
    public struct Stage
    {
        public int World;
        public int Level;

        public Stage(int world, int level)
        {
            World = world;
            Level = level;
        }

        /// <summary>True when this stage comes at or after the other one.</summary>
        public bool IsAtOrAfter(Stage other)
        {
            if (World != other.World)
            {
                return World > other.World;
            }

            return Level >= other.Level;
        }

        public bool Equals(Stage other)
        {
            return World == other.World && Level == other.Level;
        }

        public override string ToString()
        {
            return World + "-" + Level;
        }
    }

    /// <summary>
    /// The teaching order: when each cloud unlocks. A level offers what has
    /// been unlocked so far, so the learner meets a small number of new ideas
    /// at a time.
    /// </summary>
    public static class CloudCurriculum
    {
        private static readonly Stage Start = new Stage(1, 1);

        /// <summary>The stage each cloud unlocks in.</summary>
        public static Stage UnlocksIn(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cumulus:      return new Stage(1, 1);
                case CloudType.Stratus:      return new Stage(1, 1);
                case CloudType.Cirrus:       return new Stage(1, 2);
                case CloudType.Nimbus:       return new Stage(2, 1);
                case CloudType.Cumulonimbus: return new Stage(4, 1);
                default:                     return Start;
            }
        }

        /// <summary>Whether a cloud has been unlocked by the given stage.</summary>
        public static bool IsAvailable(CloudType type, Stage stage)
        {
            return stage.IsAtOrAfter(UnlocksIn(type));
        }

        /// <summary>Everything the learner may use at this stage, in number key order.</summary>
        public static IList<CloudType> AvailableAt(Stage stage)
        {
            List<CloudType> available = new List<CloudType>();
            for (int key = 1; key <= CloudScience.KeyCount; key++)
            {
                CloudType type = CloudScience.ForKey(key);
                if (IsAvailable(type, stage))
                {
                    available.Add(type);
                }
            }

            return available;
        }

        /// <summary>The clouds that unlock in exactly this stage. Can be empty.</summary>
        public static IList<CloudType> NewAt(Stage stage)
        {
            List<CloudType> fresh = new List<CloudType>();
            for (int key = 1; key <= CloudScience.KeyCount; key++)
            {
                CloudType type = CloudScience.ForKey(key);
                if (UnlocksIn(type).Equals(stage))
                {
                    fresh.Add(type);
                }
            }

            return fresh;
        }

        /// <summary>Rain is off in World 1, so stratus there is only a bridge.</summary>
        public static bool RainFallsIn(int world)
        {
            return world >= 2;
        }
    }
}

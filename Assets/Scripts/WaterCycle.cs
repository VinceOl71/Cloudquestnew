namespace CloudQuest
{
    /// <summary>The four stages of the water cycle, in the order they happen.</summary>
    public enum WaterCycleStage
    {
        Evaporation,
        Condensation,
        Precipitation,
        Collection
    }

    /// <summary>
    /// The checklist World 3 shows on screen. A stage only ticks once every
    /// stage before it has ticked, so the learner sees the cycle in order.
    /// Level 3-1 covers Evaporation to Condensation; Level 3-2 starts with
    /// those two already ticked and covers Precipitation to Collection.
    /// </summary>
    public class WaterCycleChecklist
    {
        private const int StageCount = 4;

        private readonly bool[] ticked = new bool[StageCount];
        private readonly WaterCycleStage last;

        public WaterCycleChecklist(WaterCycleStage first, WaterCycleStage last)
        {
            this.last = last;
            for (int i = 0; i < (int)first; i++)
            {
                ticked[i] = true;
            }
        }

        public bool IsTicked(WaterCycleStage stage) => ticked[(int)stage];

        /// <summary>Ticks the stage if it is the next one; returns false otherwise.</summary>
        public bool Tick(WaterCycleStage stage)
        {
            int index = (int)stage;
            if (ticked[index])
            {
                return false;
            }
            for (int i = 0; i < index; i++)
            {
                if (!ticked[i])
                {
                    return false;
                }
            }
            ticked[index] = true;
            return true;
        }

        public bool LevelDone
        {
            get
            {
                for (int i = 0; i <= (int)last; i++)
                {
                    if (!ticked[i])
                    {
                        return false;
                    }
                }
                return true;
            }
        }

        public WaterCycleStage Last => last;

        public static string Label(WaterCycleStage stage) => ((int)stage + 1) + ". " + stage;
    }
}

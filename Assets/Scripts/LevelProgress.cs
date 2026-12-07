using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Which level this scene is, written World-Level, and therefore which
    /// clouds the learner may use and whether rain falls.
    /// </summary>
    public class LevelProgress : MonoBehaviour
    {
        [Tooltip("World number, counting from 1. Rain is off in World 1.")]
        [SerializeField] private int world = 1;

        [Tooltip("Level within the world, counting from 1. World 1 level 2 is shown as 1-2.")]
        [SerializeField] private int level = 1;

        public int World { get { return world; } }

        public int Level { get { return level; } }

        public Stage Stage { get { return new Stage(world, level); } }

        /// <summary>Shown on screen, for example "1-2".</summary>
        public string Label { get { return Stage.ToString(); } }

        /// <summary>The clouds that unlock in this level. Can be empty.</summary>
        public IList<CloudType> NewClouds { get { return CloudCurriculum.NewAt(Stage); } }

        /// <summary>Whether the learner has unlocked this cloud yet.</summary>
        public bool Allows(CloudType type) { return CloudCurriculum.IsAvailable(type, Stage); }

        /// <summary>Whether clouds in this level rain.</summary>
        public bool RainFalls { get { return CloudCurriculum.RainFallsIn(world); } }
    }
}

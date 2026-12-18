# Quirko — Complete Project Context & Product Specification

## 1. Project Overview

**Project name:** Quirko  
**Primary hackathon theme:** AI in Education  
**Secondary impact area:** Accessible Education  
**Brand personality:** Playful  
**Naming style:** Quirky  
**Preferred name:** Quirko  
**Proposed tagline:** Learn weird. Remember better.

### Product Vision

Quirko is an adaptive AI-powered learning companion designed to help students understand, learn, connect, and remember difficult academic concepts through personalized and unconventional learning techniques.

The central idea is that students do not all learn in the same way. Some understand concepts through visualizations, others through stories, analogies, mnemonics, examples, music, or repeated practice.

Instead of forcing students into one learning method, Quirko provides different ways to learn the same concept and adapts its approach according to the student's understanding and performance.

Quirko aims to move beyond content generation and become an intelligent learning system that understands what a student knows, identifies what they misunderstand, and determines what they should learn or revise next.

---

## 2. Hackathon Context

### Ryze Hacks 2026

The project is being developed for Ryze Hacks, a virtual student hackathon organized by Ryze.

The hackathon has three major themes:

1. AI in Education
2. Accessible Education
3. Student Wellbeing & Productivity

The judging criteria discussed include:

| Criterion | Weight |
|---|---:|
| Innovation | 20% |
| Impact | 25% |
| Technical Execution | 25% |
| User Experience | 15% |
| Presentation | 15% |

### Selected Theme: AI in Education

AI in Education is the strongest fit for Quirko.

The product's core capabilities involve:
- Adaptive teaching.
- Personalized learning experiences.
- AI-generated explanations and learning material.
- Misconception detection.
- Intelligent learning recommendations.
- Knowledge and retention tracking.

Accessible Education is a secondary impact area because Quirko can provide different explanation formats, language options, and alternative ways to understand difficult topics.

Student Wellbeing & Productivity is not the primary focus. Although better learning experiences may reduce study frustration and improve study efficiency, Quirko is fundamentally an educational product.

### Strategic Objective

The project should demonstrate meaningful educational intelligence rather than simply adding an AI chatbot to an existing study application.

The strongest technical and product differentiators should be:
- Adaptive Learning Engine.
- Learning Debugger.
- Retention Intelligence.
- Personalized teaching techniques.

---

## 3. Understanding Ryze and Product Differentiation

The Ryze website was shared to understand the organizer's existing product and identify opportunities for a complementary project.

The important strategic observation is that Quirko should not attempt to recreate Ryze's existing study-management experience.

### Product Positioning

**Ryze:** Helps students organize and manage their studying.

**Quirko:** Helps students understand difficult concepts, identify knowledge gaps, and remember what they study.

The two products can complement one another.

### Areas Quirko Should Avoid Competing Directly In

Quirko should not make these its primary selling points:

- Study planners and calendars.
- Generic productivity dashboards.
- Focus timers.
- Basic task management.
- Generic AI chat.
- Simple note summarization.

These features may exist in some form as supporting functionality, but they should not define the product.

### Quirko's Differentiating Opportunities

| Area | Conventional study tools | Quirko |
|---|---|---|
| Learning material | Notes and summaries | Interactive, concept-oriented learning |
| Teaching | Mostly fixed explanations | Multiple adaptive teaching approaches |
| Personalization | Preferences and schedules | Adaptation based on learning performance |
| Mistakes | Shows incorrect answers | Investigates recurring misconceptions |
| Revision | User-managed revision | Intelligent recall and revision scheduling |
| Progress | Topics completed | Understanding and demonstrated retention |
| Learning approach | Primarily conventional | Creative, flexible and evidence-informed |

### Strategic Position

Quirko should position itself as a specialized learning-intelligence layer that could complement a broader student platform such as Ryze.

The opportunity is not to replace Ryze. It is to offer a capability that a study-management platform could potentially integrate to improve how students actually learn.

This is a product hypothesis, not a confirmed statement about Ryze's integration plans or judging preferences.

---

## 4. The Problem Quirko Solves

Students frequently encounter difficulties when studying complex academic material.

Common problems include:

1. Difficult concepts are often explained in only one conventional format.
2. Students may memorize definitions without understanding the underlying concepts.
3. Students struggle to distinguish similar concepts.
4. Students forget information after initially understanding it.
5. Students often cannot identify why they repeatedly make the same mistakes.
6. Conventional revision approaches do not always account for individual weaknesses.
7. AI-generated summaries may make material shorter without making it easier to understand.

### Core Problem Statement

Students need more than summarized notes and generated answers. They need an adaptive learning experience that helps them understand difficult concepts, identifies why they struggle, and reinforces their knowledge until they can independently recall and apply it.

### Proposed Solution

Quirko transforms academic material into personalized learning experiences using AI-generated teaching techniques, performance-based adaptation, misconception detection, and retention-focused practice.

---

## 5. Target Audience

### Initial Target Audience

Exam-oriented students, particularly school and college students preparing for:

- Semester examinations.
- University examinations.
- Technical and engineering subjects.
- Competitive examinations.
- Concept-heavy academic courses.

The initial product should prioritize students who already have a syllabus, notes, PDFs, or other study material and want to understand and retain that information more effectively.

### Initial Learning Domains

Potential initial subjects include:

- Computer Networks.
- Database Management Systems.
- Operating Systems.
- Artificial Intelligence.
- Mathematics.
- Science subjects.
- Other concept-heavy academic subjects.

The architecture should remain subject-independent rather than being designed exclusively for engineering students.

---

## 6. Core Product Philosophy

Quirko should follow these principles:

### 6.1 Accuracy Before Creativity

Creative explanations must preserve the underlying technical or academic meaning.

A funny analogy is useful only if it helps explain the actual concept.

### 6.2 Personalization Through Performance

The system should not assume that a student's selected learning preference is necessarily their most effective learning approach.

It should use observed learning performance to recommend and adapt teaching techniques.

### 6.3 Understanding Before Memorization

Students should understand the concept before being encouraged to memorize it.

### 6.4 Retention Over Content Consumption

Completing a lesson or viewing a mnemonic does not prove that the student has learned something.

Quirko should measure independent recall and application.

### 6.5 Student Autonomy

Students should be able to select, customize, or reject suggested learning approaches.

### 6.6 No Forced Gamification

The product can be playful without turning every activity into points, badges, leaderboards, or streaks.

---

## 7. Core Features and Functional Modules

### 7.1 Learning Material Ingestion

Students should be able to provide their study material through two methods.

**A. Uploading material**
- PDF files.
- Documents.
- Images of handwritten notes.
- Digital notes.
- Other supported educational documents.

**B. Manual input**
- Topic names.
- Individual concepts.
- Syllabus text.
- Headings and subheadings.
- Pasted study material.

#### Processing

After receiving material, Quirko should:

1. Extract relevant text.
2. Identify chapters and headings.
3. Detect important concepts.
4. Identify relationships between concepts.
5. Build a structured topic hierarchy.
6. Identify possible prerequisite relationships.
7. Generate a proposed learning outline.
8. Allow the student to review and approve the outline.

The system should avoid treating every paragraph as an independent learning topic.

### 7.2 Concept-Based Learning Studio

This is the central learning interface.

Students should be able to select a topic and learn it through different teaching approaches.

Possible techniques include:

| Technique | Description |
|---|---|
| Mnemonics | Acronyms, acrostics, keywords and rhymes |
| Absurd stories | Unusual stories that connect concepts |
| Analogies | Explaining abstract concepts using familiar situations |
| Visualization | Visual representations and mental imagery |
| Music and rhythm | Original songs, rhythmic recitations and patterns |
| Feynman technique | Students explain a concept in their own words |
| Worked examples | Learning through practical examples |
| Comparison tables | Distinguishing similar concepts |
| Active recall | Retrieving information without looking at notes |
| Memory palace | Connecting information with imagined locations |
| Pre-chapter guessing | Predicting content before studying it |
| Interleaved practice | Mixing related concepts during practice |

The system should choose suitable techniques based on the topic and student's performance rather than applying every technique to every concept.

### 7.3 Adaptive Teaching Techniques

This is one of Quirko's most important features.

Students should have two ways of influencing how they learn:

**Student-selected approaches**

Students can select their preferred learning technique or presentation style.

**AI-recommended approaches**

Quirko can recommend an approach based on:
- Concept complexity.
- Type of information.
- Previous performance.
- Repeated mistakes.
- Recall accuracy.
- Student feedback.

The system should be capable of changing its approach when the current method is ineffective.

For example:

A student may initially receive a mnemonic for learning the OSI model. If they remember the mnemonic but cannot explain the responsibilities of each layer, Quirko should switch to a different teaching method.

The objective is to adapt the teaching method, not simply generate more content.

### 7.4 Learning Themes and Customization

Students should be able to customize the presentation style of generated learning material.

Potential themes:

1. Comedy & Absurd.
2. Fantasy & Adventure.
3. Pop Culture.
4. Music & Rhythm.
5. Mystery & Detective.
6. Sports.
7. Minimalist.
8. Visual & Artistic.

Additional customization:

- Explanation complexity.
- Humor intensity.
- Explanation length.
- Language.
- Example domain.
- Preferred learning technique.

For example, the same technical concept could be explained through:
- A detective investigation.
- A fantasy adventure.
- A humorous story.
- A conventional academic explanation.

Important distinction: themes should change presentation, not factual meaning.

Quirko must also explain the limitations of analogies where necessary.

### 7.5 Pre-Chapter Guessing

A student can explore a chapter before studying it.

Quirko:

1. Extracts chapter headings and subheadings.
2. Generates approximately five introductory questions.
3. Asks the student to predict or guess the answers.
4. Records their initial understanding.
5. Provides corrective feedback.
6. Introduces the actual concepts.
7. Revisits the questions after learning.

This creates an opportunity for students to activate prior knowledge and identify gaps before beginning a chapter.

### 7.6 Learning Debugger

**One of the strongest proposed differentiators.**

Rather than simply identifying an incorrect answer, Quirko attempts to understand the nature of the student's difficulty.

Potential categories:

- Recall failure.
- Conceptual misunderstanding.
- Confusion between related concepts.
- Missing prerequisite knowledge.
- Incorrect application of a formula or procedure.

The diagnosis should be based on observed evidence, not unsupported assumptions.

#### Example: Atomicity vs Isolation

A student repeatedly confuses Atomicity and Isolation in DBMS.

A conventional quiz system may simply mark the answer incorrect.

Quirko should:

1. Detect a recurring confusion between the two concepts.
2. Examine the student's answers and explanations.
3. Identify whether the problem is conceptual distinction or recall, if the evidence supports that diagnosis.
4. Generate a contrasting explanation.
5. Use a memorable story or analogy to distinguish the concepts.
6. Ask a new question without showing the explanation.
7. Evaluate whether the student can now distinguish the concepts.
8. Schedule a later recall check.

This makes Quirko a learning-debugging system rather than just a question generator.

### 7.7 Recall and Retention Center

Quirko should support multiple methods of reinforcing previously learned concepts.

Possible activities:

- Flashcards.
- Multiple-choice quizzes.
- Fill-in-the-blanks.
- Short-answer questions.
- Explain-in-your-own-words challenges.
- Mixed-topic practice.
- Delayed recall tests.
- Confidence-based self-assessment.

#### Spaced Repetition

The system should schedule revision according to:
- Previous performance.
- Recall accuracy.
- Repeated mistakes.
- Confidence versus correctness.
- Time since last successful recall.
- Topic difficulty.

The purpose is to help students revisit concepts before they are forgotten.

#### Important Measurement Principle

A student recognizing a previously generated mnemonic should not automatically be considered to have mastered the concept.

Quirko must test whether the student can independently recall and explain the underlying information.

### 7.8 Knowledge Map

Quirko should represent a student's learning progress through a topic graph.

The graph should show:
- Concepts.
- Topic relationships.
- Prerequisite dependencies.
- Learning progress.
- Weak areas.
- Retained concepts.

Possible learning states:

| State | Meaning |
|---|---|
| Not explored | Student has not started the concept |
| Learning | Student is currently studying it |
| Needs revision | Some understanding exists, but recall needs reinforcement |
| Struggling | Repeated errors or significant knowledge gaps |
| Retained | Demonstrated independent recall and understanding |

The knowledge map should help students understand how their topics connect and what they should focus on next.

### 7.9 Exam Preparation Mode

Exam mode should support students preparing for a specific examination.

Potential inputs:
- Examination date.
- Syllabus.
- Topics already covered.
- Available study time.
- Priority topics.
- Previous performance.

Potential functionality:
- Syllabus coverage tracking.
- Weak-topic identification.
- Revision prioritization.
- Mixed-topic practice.
- Practice tests.
- Revision sheets.
- Adaptive revision schedules.

Quirko should not make unsupported predictions about examination questions. Predictions should only be offered where relevant past-paper data or other evidence exists.

---

## 8. Main User Experience

The application should have five main destinations.

| Destination | Purpose |
|---|---|
| Dashboard | Overall progress, upcoming revisions and recommended activities |
| My Learning | Uploaded materials, subjects, chapters and topics |
| Learning Studio | Interactive concept learning |
| Recall Center | Flashcards, quizzes and spaced repetition |
| Knowledge Map | Topic relationships, mastery and learning gaps |

### Proposed Core User Journey

1. Student creates a learning space.
2. Student uploads a PDF or enters a syllabus/topic.
3. Quirko extracts and organizes the material.
4. Student reviews the generated topic hierarchy.
5. Student chooses a topic.
6. Quirko offers an initial learning experience.
7. Student studies using a suitable technique.
8. Student attempts a recall activity.
9. Quirko analyzes the response.
10. The Learning Debugger identifies a possible issue.
11. Quirko changes the teaching approach if necessary.
12. Student attempts another assessment.
13. Quirko updates the knowledge map and schedules future revision.

This journey should be the foundation of the product experience.

---

## 9. Proposed System Architecture (Initial Proposal)

> **Note:** See [ARCHITECTURE.md](./ARCHITECTURE.md) for the finalized MVP implementation decisions (pure Python deterministic Learning Engine, Google Gemini API adapter, Core 6 MVP techniques, and resolved Section 15 questions).

---

## 10. MVP Feature Prioritization

### Essential Features

- PDF upload and manual topic entry.
- Topic and concept extraction.
- Structured learning outline.
- Concept explanations.
- Multiple learning techniques.
- Theme customization.
- Mnemonic, story and analogy generation.
- Active recall quizzes.
- Basic performance tracking.
- Personalized learning recommendations.

### High-Priority Differentiators

- Learning Debugger.
- Adaptive teaching techniques.
- Spaced repetition.
- Knowledge Map.
- Pre-chapter guessing.
- Feynman teach-back.
- Exam preparation mode.

### Future Possibilities

- Original songs and audio learning.
- Voice-based learning.
- Interactive memory palace.
- Collaborative learning rooms.
- More advanced multilingual learning.
- Offline-first learning with WebAssembly.
- Browser extension.

---

## 11. Product Differentiation and Judging Strategy

Quirko should be presented as an intelligent educational system, not an AI content generator.

- **Innovation:** Demonstrate that the same concept can be taught through different approaches and that Quirko can change those approaches based on student performance.
- **Impact:** Demonstrate how the system can help students who struggle with conventional explanations and rote memorization.
- **Technical Execution:** Demonstrate grounded AI generation, learning performance analysis, knowledge graph processing, adaptive recommendations, and deterministic learning intelligence.
- **User Experience:** Show a complete learning journey instead of disconnected feature demonstrations.
- **Presentation:** Use a realistic academic example to demonstrate the difference between generating content and actually helping someone learn.

---

## 12. Recommended Demonstration Scenario

> **Note:** While this initial product specification sketched a DBMS ACID example, the finalized application ships an isolated **Computer Networks — Understanding the OSI Reference Model** interactive demo experience:

1. Enter via **Explore Interactive Demo** on the landing page (or upload a Computer Networks chapter).
2. Quirko preloads the seven OSI layers (`Application`, `Presentation`, `Session`, `Transport`, `Network`, `Data Link`, `Physical`) with prerequisite and confusion relationships.
3. In **Learn** (Learning Studio), explore grounded techniques such as the *"All People Seem To Need Data Processing"* **Mnemonic** on **Application Layer** and an **Absurd Story** on **Transport Layer**, complete with source citations and analogy limitations.
4. On **Today** or **Network Layer**, inspect a realistic seeded confusion where the student mixed up **Network Layer** (Layer 3 IP addressing & routers) with **Transport Layer** (Layer 4 TCP/UDP ports & segmentation).
5. The **Learning Debugger** diagnoses `concept_confusion`, switches strategy to a side-by-side **Comparison Table**, and presents an unassisted reassessment check.
6. The student explains the distinction without assistance via **Verify & Untangle**.
7. Mastery and the **Knowledge Map** update immediately.
8. A spaced-repetition review is scheduled via FSRS in **Practice**, with **Restore Initial Demo** available to reset the workspace.

---

## 13. Branding and Visual Identity

- **Preferred Name:** Quirko
- **Brand Personality:** Playful, Curious, Quirky, Modern, Approachable, Intelligent without being overly academic
- **Primary Tagline:** Learn weird. Remember better.
- **Palette:**
  - Deep navy: `#17182B`
  - Tangerine: `#FFB45D`
  - Lavender: `#9B8CFF`
  - Mint: `#70D6B2`
  - Warm cream: `#FFF2D9`
- **Logo concept:** Stylized Q with a spark or unexpected twist

---

## 14. Decisions Made & Next Steps

See [ARCHITECTURE.md](./ARCHITECTURE.md) for all finalized architectural decisions and resolutions to Section 15's open questions.

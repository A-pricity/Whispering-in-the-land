import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

/**
 * Quiz Creation Store
 * 管理测验创建流程的所有状态
 */
export const useQuizCreationStore = defineStore('quizCreation', () => {
  // ==================== 状态定义 ====================
  
  // 当前步骤 (1-6)
  const currentStep = ref(1)
  
  // 测验类型: 'single' | 'comprehensive'
  const quizType = ref('single')
  
  // 选中的诗词列表
  const selectedPoetries = ref([])
  
  // 题目来源: 'bank' | 'generate' | 'import'
  const questionSource = ref('')
  
  // 题目列表
  const questions = ref([])
  
  // 测验配置
  const quizConfig = ref({
    title: '',
    description: '',
    timeLimit: 60,
    totalScore: 100,
    passScore: 60,
    classId: null,
    startTime: null,
    endTime: null
  })
  
  // AI 生成配置
  const generationConfig = ref({
    choiceCount: 5,
    fillBlankCount: 3,
    shortAnswerCount: 2,
    difficulty: 'medium',
    customRequirements: ''
  })
  
  // 导入状态
  const importState = ref({
    file: null,
    parseResult: null,
    errors: []
  })
  
  // 草稿保存状态
  const isDraft = ref(false)
  const draftId = ref(null)
  const lastSaved = ref(null)
  
  // ==================== 计算属性 ====================
  
  // 是否为单首诗词测验
  const isSinglePoetry = computed(() => quizType.value === 'single')
  
  // 是否为综合测验
  const isComprehensive = computed(() => quizType.value === 'comprehensive')
  
  // 已选诗词数量
  const selectedPoetryCount = computed(() => selectedPoetries.value.length)
  
  // 题目总数
  const questionCount = computed(() => questions.value.length)
  
  // 计算总分
  const calculatedTotalScore = computed(() => {
    return questions.value.reduce((sum, q) => sum + (q.score || 0), 0)
  })
  
  // 是否可以进入下一步
  const canProceedToNextStep = computed(() => {
    switch (currentStep.value) {
      case 1: // 选择测验类型
        return !!quizType.value
      case 2: // 选择诗词
        if (isSinglePoetry.value) {
          return selectedPoetries.value.length === 1
        } else {
          return selectedPoetries.value.length >= 2
        }
      case 3: // 选择题目来源
        return !!questionSource.value
      case 4: // 配置题目
        return questions.value.length > 0
      case 5: // 编辑和预览
        return questions.value.length > 0 && calculatedTotalScore.value > 0
      case 6: // 发布设置
        return !!quizConfig.value.title && !!quizConfig.value.classId
      default:
        return false
    }
  })
  
  // 步骤验证状态
  const stepValidation = computed(() => ({
    1: !!quizType.value,
    2: isSinglePoetry.value 
      ? selectedPoetries.value.length === 1 
      : selectedPoetries.value.length >= 2,
    3: !!questionSource.value,
    4: questions.value.length > 0,
    5: questions.value.length > 0 && calculatedTotalScore.value > 0,
    6: !!quizConfig.value.title && !!quizConfig.value.classId
  }))
  
  // ==================== 步骤控制方法 ====================
  
  /**
   * 前往下一步
   */
  function nextStep() {
    if (canProceedToNextStep.value && currentStep.value < 6) {
      currentStep.value++
      saveDraft()
    }
  }
  
  /**
   * 返回上一步
   */
  function previousStep() {
    if (currentStep.value > 1) {
      currentStep.value--
    }
  }
  
  /**
   * 跳转到指定步骤
   */
  function goToStep(step) {
    if (step >= 1 && step <= 6) {
      currentStep.value = step
    }
  }
  
  // ==================== 测验类型方法 ====================
  
  /**
   * 设置测验类型
   */
  function setQuizType(type) {
    quizType.value = type
    // 切换类型时清空已选诗词
    selectedPoetries.value = []
  }
  
  // ==================== 诗词选择方法 ====================
  
  /**
   * 设置选中的诗词
   */
  function setSelectedPoetries(poetries) {
    selectedPoetries.value = poetries
  }
  
  /**
   * 添加诗词
   */
  function addPoetry(poetry) {
    if (isSinglePoetry.value) {
      selectedPoetries.value = [poetry]
    } else {
      const exists = selectedPoetries.value.some(p => p.id === poetry.id)
      if (!exists) {
        selectedPoetries.value.push(poetry)
      }
    }
  }
  
  /**
   * 移除诗词
   */
  function removePoetry(poetryId) {
    selectedPoetries.value = selectedPoetries.value.filter(p => p.id !== poetryId)
    // 移除与该诗词相关的题目
    questions.value = questions.value.filter(q => q.poetry_id !== poetryId)
  }
  
  /**
   * 清空诗词选择
   */
  function clearPoetries() {
    selectedPoetries.value = []
    questions.value = []
  }
  
  // ==================== 题目来源方法 ====================
  
  /**
   * 设置题目来源
   */
  function setQuestionSource(source) {
    questionSource.value = source
  }
  
  // ==================== 题目管理方法 ====================
  
  /**
   * 设置题目列表
   */
  function setQuestions(newQuestions) {
    questions.value = newQuestions.map((q, index) => ({
      ...q,
      order: index
    }))
    updateTotalScore()
  }
  
  /**
   * 添加题目
   */
  function addQuestion(question) {
    questions.value.push({
      ...question,
      order: questions.value.length
    })
    updateTotalScore()
  }
  
  /**
   * 添加多个题目
   */
  function addQuestions(newQuestions) {
    const startOrder = questions.value.length
    const questionsWithOrder = newQuestions.map((q, index) => ({
      ...q,
      order: startOrder + index
    }))
    questions.value.push(...questionsWithOrder)
    updateTotalScore()
  }
  
  /**
   * 更新题目
   */
  function updateQuestion(index, updatedQuestion) {
    if (index >= 0 && index < questions.value.length) {
      questions.value[index] = {
        ...questions.value[index],
        ...updatedQuestion
      }
      updateTotalScore()
    }
  }
  
  /**
   * 删除题目
   */
  function removeQuestion(index) {
    if (index >= 0 && index < questions.value.length) {
      questions.value.splice(index, 1)
      // 重新排序
      questions.value.forEach((q, i) => {
        q.order = i
      })
      updateTotalScore()
    }
  }
  
  /**
   * 删除题目（通过ID）
   */
  function removeQuestionById(questionId) {
    const index = questions.value.findIndex(q => q.id === questionId)
    if (index !== -1) {
      removeQuestion(index)
    }
  }
  
  /**
   * 清空所有题目
   */
  function clearQuestions() {
    questions.value = []
    updateTotalScore()
  }
  
  /**
   * 重新排序题目
   */
  function reorderQuestions(newOrder) {
    questions.value = newOrder.map((q, index) => ({
      ...q,
      order: index
    }))
  }
  
  /**
   * 更新题目分值
   */
  function updateQuestionScore(index, score) {
    if (index >= 0 && index < questions.value.length) {
      questions.value[index].score = score
      updateTotalScore()
    }
  }
  
  /**
   * 更新总分
   */
  function updateTotalScore() {
    quizConfig.value.totalScore = calculatedTotalScore.value
  }
  
  // ==================== AI 生成配置方法 ====================
  
  /**
   * 设置生成配置
   */
  function setGenerationConfig(config) {
    generationConfig.value = {
      ...generationConfig.value,
      ...config
    }
  }
  
  /**
   * 重置生成配置
   */
  function resetGenerationConfig() {
    generationConfig.value = {
      choiceCount: 5,
      fillBlankCount: 3,
      shortAnswerCount: 2,
      difficulty: 'medium',
      customRequirements: ''
    }
  }
  
  // ==================== 导入状态方法 ====================
  
  /**
   * 设置导入文件
   */
  function setImportFile(file) {
    importState.value.file = file
  }
  
  /**
   * 设置导入解析结果
   */
  function setImportParseResult(result) {
    importState.value.parseResult = result
    importState.value.errors = result.errors || []
  }
  
  /**
   * 清空导入状态
   */
  function clearImportState() {
    importState.value = {
      file: null,
      parseResult: null,
      errors: []
    }
  }
  
  // ==================== 测验配置方法 ====================
  
  /**
   * 更新测验配置
   */
  function updateQuizConfig(config) {
    quizConfig.value = {
      ...quizConfig.value,
      ...config
    }
  }
  
  /**
   * 设置测验标题
   */
  function setQuizTitle(title) {
    quizConfig.value.title = title
  }
  
  /**
   * 设置测验描述
   */
  function setQuizDescription(description) {
    quizConfig.value.description = description
  }
  
  /**
   * 设置时间限制
   */
  function setTimeLimit(minutes) {
    quizConfig.value.timeLimit = minutes
  }
  
  /**
   * 设置及格分
   */
  function setPassScore(score) {
    quizConfig.value.passScore = score
  }
  
  /**
   * 设置班级
   */
  function setClassId(classId) {
    quizConfig.value.classId = classId
  }
  
  /**
   * 设置开始时间
   */
  function setStartTime(time) {
    quizConfig.value.startTime = time
  }
  
  /**
   * 设置结束时间
   */
  function setEndTime(time) {
    quizConfig.value.endTime = time
  }
  
  // ==================== 数据持久化方法 ====================
  
  /**
   * 保存草稿到 localStorage
   */
  function saveDraft() {
    const draftData = {
      currentStep: currentStep.value,
      quizType: quizType.value,
      selectedPoetries: selectedPoetries.value,
      questionSource: questionSource.value,
      questions: questions.value,
      quizConfig: quizConfig.value,
      generationConfig: generationConfig.value,
      importState: {
        ...importState.value,
        file: null // 不保存文件对象
      },
      timestamp: Date.now()
    }
    
    try {
      localStorage.setItem('quiz_creation_draft', JSON.stringify(draftData))
      isDraft.value = true
      lastSaved.value = new Date()
    } catch (error) {
      console.error('保存草稿失败:', error)
    }
  }
  
  /**
   * 从 localStorage 加载草稿
   */
  function loadDraft() {
    try {
      const draftData = localStorage.getItem('quiz_creation_draft')
      if (draftData) {
        const parsed = JSON.parse(draftData)
        
        currentStep.value = parsed.currentStep || 1
        quizType.value = parsed.quizType || 'single'
        selectedPoetries.value = parsed.selectedPoetries || []
        questionSource.value = parsed.questionSource || ''
        questions.value = parsed.questions || []
        quizConfig.value = parsed.quizConfig || {
          title: '',
          description: '',
          timeLimit: 60,
          totalScore: 100,
          passScore: 60,
          classId: null,
          startTime: null,
          endTime: null
        }
        generationConfig.value = parsed.generationConfig || {
          choiceCount: 5,
          fillBlankCount: 3,
          shortAnswerCount: 2,
          difficulty: 'medium',
          customRequirements: ''
        }
        importState.value = parsed.importState || {
          file: null,
          parseResult: null,
          errors: []
        }
        
        isDraft.value = true
        lastSaved.value = parsed.timestamp ? new Date(parsed.timestamp) : null
        
        return true
      }
    } catch (error) {
      console.error('加载草稿失败:', error)
    }
    return false
  }
  
  /**
   * 删除草稿
   */
  function deleteDraft() {
    try {
      localStorage.removeItem('quiz_creation_draft')
      isDraft.value = false
      draftId.value = null
      lastSaved.value = null
    } catch (error) {
      console.error('删除草稿失败:', error)
    }
  }
  
  /**
   * 检查是否有草稿
   */
  function hasDraft() {
    return !!localStorage.getItem('quiz_creation_draft')
  }
  
  // ==================== 重置方法 ====================
  
  /**
   * 重置所有状态
   */
  function reset() {
    currentStep.value = 1
    quizType.value = 'single'
    selectedPoetries.value = []
    questionSource.value = ''
    questions.value = []
    quizConfig.value = {
      title: '',
      description: '',
      timeLimit: 60,
      totalScore: 100,
      passScore: 60,
      classId: null,
      startTime: null,
      endTime: null
    }
    generationConfig.value = {
      choiceCount: 5,
      fillBlankCount: 3,
      shortAnswerCount: 2,
      difficulty: 'medium',
      customRequirements: ''
    }
    importState.value = {
      file: null,
      parseResult: null,
      errors: []
    }
    isDraft.value = false
    draftId.value = null
    lastSaved.value = null
  }
  
  /**
   * 完成创建并重置
   */
  function completeCreation() {
    deleteDraft()
    reset()
  }
  
  // ==================== 导出数据方法 ====================
  
  /**
   * 获取用于提交的测验数据
   */
  function getQuizData() {
    return {
      quiz_type: quizType.value,
      poetry_ids: selectedPoetries.value.map(p => p.id),
      title: quizConfig.value.title,
      description: quizConfig.value.description,
      time_limit: quizConfig.value.timeLimit,
      total_score: quizConfig.value.totalScore,
      pass_score: quizConfig.value.passScore,
      class_id: quizConfig.value.classId,
      start_time: quizConfig.value.startTime,
      end_time: quizConfig.value.endTime,
      questions: questions.value.map(q => ({
        question_type: q.question_type,
        content: q.content,
        options: q.options,
        correct_answer: q.correct_answer,
        score: q.score,
        difficulty: q.difficulty,
        explanation: q.explanation,
        poetry_id: q.poetry_id,
        source_exercise_id: q.source_exercise_id,
        order: q.order
      }))
    }
  }
  
  // ==================== 返回 Store API ====================
  
  return {
    // 状态
    currentStep,
    quizType,
    selectedPoetries,
    questionSource,
    questions,
    quizConfig,
    generationConfig,
    importState,
    isDraft,
    draftId,
    lastSaved,
    
    // 计算属性
    isSinglePoetry,
    isComprehensive,
    selectedPoetryCount,
    questionCount,
    calculatedTotalScore,
    canProceedToNextStep,
    stepValidation,
    
    // 步骤控制
    nextStep,
    previousStep,
    goToStep,
    
    // 测验类型
    setQuizType,
    
    // 诗词选择
    setSelectedPoetries,
    addPoetry,
    removePoetry,
    clearPoetries,
    
    // 题目来源
    setQuestionSource,
    
    // 题目管理
    setQuestions,
    addQuestion,
    addQuestions,
    updateQuestion,
    removeQuestion,
    removeQuestionById,
    clearQuestions,
    reorderQuestions,
    updateQuestionScore,
    updateTotalScore,
    
    // AI 生成配置
    setGenerationConfig,
    resetGenerationConfig,
    
    // 导入状态
    setImportFile,
    setImportParseResult,
    clearImportState,
    
    // 测验配置
    updateQuizConfig,
    setQuizTitle,
    setQuizDescription,
    setTimeLimit,
    setPassScore,
    setClassId,
    setStartTime,
    setEndTime,
    
    // 数据持久化
    saveDraft,
    loadDraft,
    deleteDraft,
    hasDraft,
    
    // 重置
    reset,
    completeCreation,
    
    // 导出数据
    getQuizData
  }
})

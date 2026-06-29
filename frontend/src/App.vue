<template>
  <div class="container">
    <el-container>
      <el-header>
        <div class="header-content">
          <div>
            <h1>考研数学二智能教学平台</h1>
            <p>基于知识图谱与 LightGCN 图神经网络 | 智能学习路径规划 | 个性化习题推荐</p>
          </div>
          <div class="header-user">
            <template v-if="currentUser">
              <el-tag type="primary" effect="plain">{{ currentUser }}</el-tag>
              <el-button text type="primary" @click="logout">退出</el-button>
            </template>
            <el-button v-else type="primary" size="small" @click="showLoginDialog = true">登录</el-button>
          </div>
        </div>
      </el-header>

      <!-- 顶部数据卡片：同学习人数 · 考研倒计时 · 实时时钟 -->
      <div class="top-cards">
        <div class="top-card">
          <div class="top-card-icon icon-blue">
            <el-icon :size="32"><UserFilled /></el-icon>
          </div>
          <div class="top-card-body">
            <span class="top-card-label">正在和你一起学习</span>
            <span class="top-card-value value-blue">{{ animatedStudentCount }} 位同学</span>
          </div>
        </div>
        <div class="top-card">
          <div class="top-card-icon icon-orange">
            <el-icon :size="32"><Calendar /></el-icon>
          </div>
          <div class="top-card-body">
            <span class="top-card-label">距离2027考研还有</span>
            <span class="top-card-value value-orange">{{ countdownText }}</span>
          </div>
        </div>
        <div class="top-card">
          <div class="top-card-icon icon-green">
            <el-icon :size="32"><Clock /></el-icon>
          </div>
          <div class="top-card-body">
            <span class="top-card-label">当前北京时间</span>
            <span class="top-card-value value-green">{{ currentTimeText }}</span>
          </div>
        </div>
      </div>

      <el-tabs v-model="activeTab" class="main-tabs">
        <!-- 知识图谱 -->
        <el-tab-pane label="知识图谱" name="graph">
          <el-card class="graph-card">
            <template #header>
              <div class="card-header">
                <span>考研数学二知识图谱可视化</span>
                <div class="header-controls">
                  <!-- 节点类型过滤开关 -->
                  <div class="filter-switches">
                    <el-switch v-model="showKnowledge" active-text="知识点" @change="filterGraph" />
                    <el-switch v-model="showExam" active-text="真题" @change="filterGraph" />
                    <el-switch v-model="showFormula" active-text="公式" @change="filterGraph" />
                    <el-switch v-model="showType" active-text="题型" @change="filterGraph" />
                  </div>
                  <!-- 章节筛选 -->
                  <el-select v-model="selectedChapter" placeholder="全部章节" @change="filterGraph" clearable style="margin-left: 10px; width: 160px;">
                    <el-option label="全部章节" value="" />
                    <el-option label="函数、极限、连续" value="函数极限连续" />
                    <el-option label="一元函数微分学" value="一元函数微分学" />
                    <el-option label="一元函数积分学" value="一元函数积分学" />
                    <el-option label="多元函数微分学" value="多元函数微分学" />
                    <el-option label="常微分方程" value="常微分方程" />
                    <el-option label="线性代数" value="线性代数" />
                  </el-select>
                  <el-button type="success" @click="initMath2Graph" :loading="initLoading" style="margin-left: 10px;">
                    初始化图谱
                  </el-button>
                  <el-button type="primary" @click="loadGraphData" :loading="graphLoading">
                    刷新数据
                  </el-button>
                </div>
              </div>
            </template>
            <!-- 统计卡片 -->
            <div class="graph-stats">
              <el-row :gutter="20">
                <el-col :span="6">
                  <div class="stat-card">
                    <div class="stat-value">{{ stats.totalNodes }}</div>
                    <div class="stat-label">知识点总数</div>
                  </div>
                </el-col>
                <el-col :span="6">
                  <div class="stat-card">
                    <div class="stat-value">{{ stats.totalEdges }}</div>
                    <div class="stat-label">关系总数</div>
                  </div>
                </el-col>
                <el-col :span="6">
                  <div class="stat-card">
                    <div class="stat-value">{{ stats.examCount }}</div>
                    <div class="stat-label">真题总数</div>
                  </div>
                </el-col>
                <el-col :span="6">
                  <div class="stat-card">
                    <div class="stat-value">{{ stats.formulaCount }}</div>
                    <div class="stat-label">公式总数</div>
                  </div>
                </el-col>
              </el-row>
            </div>
            <div ref="graphChart" class="graph-container"></div>
          </el-card>
        </el-tab-pane>

        <!-- 章节浏览 -->
        <el-tab-pane label="章节浏览" name="chapters">
          <el-card>
            <template #header>
              <span>知识点分类统计</span>
            </template>
            <el-row :gutter="20">
              <el-col :span="12" v-for="chapter in chapters" :key="chapter.category">
                <el-card class="chapter-card" shadow="hover">
                  <template #header>
                    <div class="chapter-header">
                      <span>{{ chapter.category }}</span>
                      <el-tag type="info">{{ chapter.count }} 个</el-tag>
                    </div>
                  </template>
                  <el-progress :percentage="Number((chapter.count / stats.totalNodes * 100).toFixed(1))" 
                    :stroke-width="8" color="#165DFF"></el-progress>
                  <el-button class="btn-secondary" size="small" @click="viewChapter(chapter)" style="margin-top:10px;">
                    查看详情
                  </el-button>
                </el-card>
              </el-col>
            </el-row>
          </el-card>
        </el-tab-pane>

        <!-- 学习路径 -->
        <el-tab-pane label="学习路径" name="path">
          <el-card>
            <template #header>
              <span>个性化学习路径推荐</span>
            </template>
            <div class="path-intro">
              <el-alert type="info" :closable="false">
                <template #title>
                  <span style="font-weight:bold">基于BFS算法的智能学习路径</span>
                </template>
                <div>根据您的薄弱知识点，通过BFS广度优先搜索自动生成循序渐进的学习路径，帮助您补全基础知识。</div>
              </el-alert>
            </div>
            <el-form inline style="margin-top:20px">
              <el-form-item label="目标知识点">
                <el-select v-model="targetNode" placeholder="选择目标知识点" filterable style="width: 300px">
                  <el-option v-for="node in nodes" :key="node.name" :label="node.name" :value="node.name">
                  </el-option>
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="recommendPath" :loading="pathLoading">生成路径</el-button>
              </el-form-item>
            </el-form>
            <div v-if="learningPath.length > 0" class="path-display">
              <div class="path-header">
                <el-alert :title="`学习目标: ${targetNode}`" type="success" :closable="false"></el-alert>
                <el-progress :percentage="pathProgress" :stroke-width="10" style="margin:15px 0"></el-progress>
                <div class="path-steps">共 {{ learningPath.length }} 步，已完成 {{ completedSteps }} 步</div>
              </div>
              <el-timeline>
                <el-timeline-item
                  v-for="(item, index) in learningPath"
                  :key="index"
                  :timestamp="`第 ${index + 1} 步`"
                  :type="index === 0 ? 'primary' : ''"
                  :hollow="index !== 0"
                  :color="item.completed ? '#67C23A' : ''"
                >
                  <div class="path-node">
                    <span :class="{ 'completed-node': item.completed }">{{ item.name }}</span>
                    <el-button size="small" :type="item.completed ? 'success' : 'primary'" 
                      @click="toggleNodeComplete(index)">
                      {{ item.completed ? '已掌握' : '标记掌握' }}
                    </el-button>
                    <el-button size="small" type="info" plain @click="removeFromPath(index)">
                      删除
                    </el-button>
                    <el-button size="small" @click="viewNodeDetail(item.name)">查看详情</el-button>
                  </div>
                </el-timeline-item>
              </el-timeline>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 错题管理 -->
        <el-tab-pane label="错题管理" name="wrong">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>错题管理</span>
                <el-button type="primary" @click="showAddWrong = true">添加错题</el-button>
              </div>
            </template>
            <!-- 错题统计 -->
            <div class="wrong-stats" v-if="wrongNotes.length > 0">
              <el-row :gutter="20">
                <el-col :span="6">
                  <div class="mini-stat">
                    <div class="mini-value">{{ wrongNotes.length }}</div>
                    <div class="mini-label">错题总数</div>
                  </div>
                </el-col>
                <el-col :span="8">
                  <div ref="wrongTypeChart" style="height:150px"></div>
                </el-col>
                <el-col :span="10">
                  <div ref="wrongKnowledgeChart" style="height:150px"></div>
                </el-col>
              </el-row>
            </div>
            <el-table :data="wrongNotes" style="width: 100%" v-if="wrongNotes.length > 0" class="unified-table">
              <el-table-column prop="question" label="题目" width="350">
                <template #default="scope">
                  <span v-html="renderLatex(scope.row.question)"></span>
                </template>
              </el-table-column>
              <el-table-column prop="knowledge_point" label="涉及知识点" width="150"></el-table-column>
              <el-table-column prop="error_type" label="错误类型" width="120">
                <template #default="scope">
                  <el-tag :type="getErrorTypeTag(scope.row.error_type)">{{ scope.row.error_type }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="created_at" label="添加时间" width="160"></el-table-column>
              <el-table-column label="操作" width="180">
                <template #default="scope">
                  <div class="action-buttons">
                    <el-button class="btn-view" size="small" @click="viewWrongDetail(scope.row)">查看</el-button>
                    <el-button class="btn-delete" size="small" @click="confirmDeleteWrongNote(scope.row)">删除</el-button>
                  </div>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-else description="暂无错题记录"></el-empty>
          </el-card>
        </el-tab-pane>

        <!-- 薄弱点诊断 -->
        <el-tab-pane label="薄弱点诊断" name="diagnosis">
          <el-card>
            <template #header>
              <div style="display:flex; justify-content:space-between; align-items:center">
                <span>薄弱知识点诊断分析</span>
                <div v-if="weakPoints.length > 0">
                  <el-button type="success" size="small" @click="addAllWeakToPath">一键攻克薄弱点</el-button>
                  <el-button type="primary" size="small" @click="practiceWeakPoints">针对性练习</el-button>
                </div>
              </div>
            </template>
            <el-button type="primary" @click="loadDiagnosis" style="margin-bottom: 20px">刷新诊断</el-button>
            
            <!-- 薄弱点概览卡片 -->
            <el-row :gutter="16" style="margin-bottom:20px" v-if="weakPoints.length > 0">
              <el-col :span="6">
                <div class="stat-card">
                  <div class="stat-value">{{ weakPoints.length }}</div>
                  <div class="stat-label">薄弱知识点</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-card">
                  <div class="stat-value">{{ totalErrors }}</div>
                  <div class="stat-label">总错误次数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-card">
                  <div class="stat-value">{{ avgMastery }}%</div>
                  <div class="stat-label">平均掌握度</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-card">
                  <div class="stat-value">{{ weakPoints.length > 0 ? learningPath.filter(p => weakPoints.some(w => w.knowledge_point === p.name)).length : 0 }}</div>
                  <div class="stat-label">已加入路径</div>
                </div>
              </el-col>
            </el-row>

            <!-- 诊断可视化 -->
            <div v-if="weakPoints.length > 0">
              <el-row :gutter="20" style="margin-bottom:20px">
                <el-col :span="12">
                  <div class="chart-card">
                    <h4>知识点掌握度雷达图</h4>
                    <div ref="radarChart" style="height:320px; width: 100%;"></div>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="chart-card">
                    <h4>薄弱知识点分布</h4>
                    <div ref="weakBarChart" style="height:320px; width: 100%;"></div>
                  </div>
                </el-col>
              </el-row>
              
              <!-- 薄弱点详情表格 -->
              <h4>薄弱知识点详情</h4>
              <el-table :data="weakPoints" style="width: 100%">
                <el-table-column prop="knowledge_point" label="薄弱知识点" width="180">
                  <template #default="scope">
                    <span :class="{'weak-point': scope.row.mastery_level < 0.4}">{{ scope.row.knowledge_point }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="error_count" label="错误次数" width="100">
                  <template #default="scope">
                    <el-tag type="danger">{{ scope.row.error_count }} 次</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="mastery_level" label="掌握度" width="150">
                  <template #default="scope">
                    <el-progress :percentage="Math.round(scope.row.mastery_level * 100)" 
                      :color="getMasteryColor(scope.row.mastery_level)"></el-progress>
                  </template>
                </el-table-column>
                <el-table-column prop="suggestion" label="改进建议">
                  <template #default="scope">
                    <span class="suggestion-text">{{ scope.row.suggestion || getDefaultSuggestion(scope.row.mastery_level) }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="320">
                  <template #default="scope">
                    <div class="weak-point-actions">
                      <el-button 
                        class="btn-view" 
                        size="small" 
                        @click="viewNodeDetail(scope.row.knowledge_point)">
                        查看详情
                      </el-button>
                      <el-button 
                        class="btn-view" 
                        size="small" 
                        @click="viewRelatedExam(scope.row.knowledge_point)">
                        相关真题
                      </el-button>
                      <el-button 
                        :class="isInPath(scope.row.knowledge_point) ? 'btn-add-path-disabled' : 'btn-add-path'" 
                        size="small"
                        :disabled="isInPath(scope.row.knowledge_point)"
                        @click="addToPath(scope.row.knowledge_point)">
                        {{ isInPath(scope.row.knowledge_point) ? '已加入' : '加入路径' }}
                      </el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <el-empty v-else>
              <template #image>
                <el-icon :size="60" color="#909399"><TrendCharts /></el-icon>
              </template>
              <template #description>
                <p>暂无诊断数据</p>
                <p style="font-size:13px;color:#909399">请先在"错题本"中添加您的错题记录，系统将自动分析薄弱点</p>
              </template>
              <el-button type="primary" @click="activeTab = 'wrong'">去添加错题</el-button>
            </el-empty>
          </el-card>
        </el-tab-pane>

        <!-- 智能推荐 -->
        <el-tab-pane label="智能推荐" name="recommend">
          <el-card>
            <template #header>
              <span>个性化习题推荐（基于LightGCN）</span>
            </template>
            <el-button type="primary" @click="getRecommendations" :loading="recommendLoading" style="margin-bottom: 20px">
              获取个性化推荐
            </el-button>
            
            <div v-if="recommendations.length > 0">
              <el-card v-for="(rec, index) in recommendations" :key="index" class="recommend-card">
                <template #header>
                  <div class="recommend-header">
                    <span class="rec-title">{{ rec.knowledge_point }}</span>
                    <el-tag :type="getPriorityType(rec.priority)" style="margin-left:10px; border-radius: 4px;">
                      {{ rec.priority === '高' ? '🔴 高' : rec.priority === '中' ? '🟡 中' : '🟢 低' }}
                    </el-tag>
                  </div>
                </template>
                <!-- 推荐理由 -->
                <div class="recommend-reason">
                  <el-alert type="success" :closable="false">
                    <template #title>推荐理由</template>
                    {{ rec.reason }}
                  </el-alert>
                </div>
                <!-- 推荐习题 -->
                <div class="recommend-exercises" v-if="rec.exercises && rec.exercises.length > 0">
                  <h4>推荐习题</h4>
                  <div v-for="(ex, i) in rec.exercises" :key="i" class="exercise-item">
                    <div class="exercise-title">{{ i+1 }}. {{ ex.title }}</div>
                    <div class="exercise-content" v-if="ex.content" v-html="renderLatex(ex.content)"></div>
                    <div class="exercise-answer">
                      <span>答案: </span>
                      <el-button size="small" @click="toggleExerciseAnswer(ex)">
                        {{ ex.showAnswer ? '隐藏答案' : '显示答案' }}
                      </el-button>
                    </div>
                    <div class="exercise-detail" v-if="ex.showAnswer">
                      <div><strong>答案:</strong> <span v-html="renderLatex(ex.answer)"></span></div>
                      <div v-if="ex.analysis"><strong>解析:</strong> <span v-html="renderLatex(ex.analysis)"></span></div>
                    </div>
                  </div>
                </div>
              </el-card>
            </div>
            <el-empty v-else description="点击上方按钮获取推荐"></el-empty>
          </el-card>
        </el-tab-pane>

        <!-- 知识点查询 -->
        <el-tab-pane label="知识点查询" name="query">
          <el-card>
            <template #header>
              <span>知识点详情查询</span>
            </template>
            <el-form inline>
              <el-form-item label="选择知识点">
                <el-select v-model="queryNode" placeholder="搜索知识点" filterable style="width: 350px">
                  <el-option v-for="node in nodes" :key="node.name" :label="node.name" :value="node.name">
                  </el-option>
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="queryKnowledge" :loading="queryLoading">查询</el-button>
              </el-form-item>
            </el-form>
            
            <div v-if="queryResult.name" class="query-result">
              <el-descriptions :column="2" border>
                <el-descriptions-item label="知识点">{{ queryResult.name }}</el-descriptions-item>
                <el-descriptions-item label="难度等级">
                  <el-tag :type="getDifficultyType(queryResult.difficulty)">Level {{ queryResult.difficulty }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="分类">{{ queryResult.category }}</el-descriptions-item>
                <el-descriptions-item label="近10年考频">{{ queryResult.frequency || 0 }} 次</el-descriptions-item>
                <el-descriptions-item label="预测掌握度" v-if="queryResult.predicted_mastery">
                  <el-progress :percentage="Math.round(queryResult.predicted_mastery * 100)" 
                    :color="getMasteryColor(queryResult.predicted_mastery)"></el-progress>
                </el-descriptions-item>
                <el-descriptions-item label="预估学习时间" v-if="queryResult.estimated_hours">
                  {{ queryResult.estimated_hours }} 小时
                </el-descriptions-item>
                <el-descriptions-item label="核心公式" :span="2" v-if="queryResult.formula">
                  <code class="formula-text" v-html="renderLatex(queryResult.formula)"></code>
                </el-descriptions-item>
                <el-descriptions-item label="描述" :span="2">{{ queryResult.description }}</el-descriptions-item>
                <el-descriptions-item label="推荐建议" :span="2" v-if="queryResult.recommendation">
                  {{ queryResult.recommendation }}
                </el-descriptions-item>
              </el-descriptions>
              
              <!-- 关联信息 -->
              <el-row :gutter="20" style="margin-top:20px" v-if="queryResult.prerequisites || queryResult.related_exams">
                <el-col :span="12" v-if="queryResult.prerequisites && queryResult.prerequisites.length > 0">
                  <el-card shadow="hover">
                    <template #header><span>前置知识点</span></template>
                    <el-tag v-for="p in queryResult.prerequisites" :key="p" style="margin:3px">{{ p }}</el-tag>
                  </el-card>
                </el-col>
                <el-col :span="12" v-if="queryResult.related_exams && queryResult.related_exams.length > 0">
                  <el-card shadow="hover">
                    <template #header><span>关联真题</span></template>
                    <el-tag type="warning" v-for="e in queryResult.related_exams" :key="e" style="margin:3px">{{ e }}</el-tag>
                  </el-card>
                </el-col>
              </el-row>
              
              <!-- 操作按钮 -->
              <div class="query-actions" style="margin-top:20px">
                <el-button type="primary" @click="addToPath(queryResult.name)">加入学习路径</el-button>
                <el-button type="success" @click="activeTab = 'recommend'; getRecommendations()">查看推荐习题</el-button>
              </div>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 智能问答 -->
        <el-tab-pane label="智能问答" name="chat">
          <el-card>
            <template #header>
              <div style="display:flex;justify-content:space-between;align-items:center">
                <span>AI 智能助教</span>
                <el-tag size="small" type="primary" effect="plain" style="font-size:11px">已接入 GLM 大模型</el-tag>
              </div>
            </template>
            <div class="chat-container">
              <div class="chat-messages" ref="chatMessages">
                <div v-for="(msg, i) in chatHistory" :key="i" :class="['chat-message', msg.role]">
                  <div class="message-avatar">{{ msg.role === 'user' ? '我' : 'AI' }}</div>
                  <div class="message-content" v-html="renderLatex(msg.content)"></div>
                </div>
              </div>
              <div class="chat-input">
                <el-input
                  v-model="userQuestion"
                  placeholder="请输入您的问题，如：什么是洛必达法则？"
                  @keyup.enter="sendQuestion"
                >
                  <template #append>
                    <el-button @click="sendQuestion" :loading="chatLoading">提问</el-button>
                  </template>
                </el-input>
              </div>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 真题练习 -->
        <el-tab-pane label="真题练习" name="practice">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>{{ selectedPracticeCategory ? `${selectedPracticeCategory} 真题练习` : '真题练习模式' }}</span>
                <el-button type="primary" @click="backToPracticeList">返回列表</el-button>
              </div>
            </template>

            <!-- 分类选择界面 -->
            <div v-if="!practiceSession.active && !practiceSession.showResult">
              <el-alert type="info" :closable="false" style="margin-bottom:20px">
                <template #title>选择练习分类</template>
                选择一个知识点分类进行针对性练习
              </el-alert>
              <el-row :gutter="15">
                <el-col :span="8" v-for="(questions, category) in practiceQuestions" :key="category">
                  <el-card shadow="hover" class="practice-category-card">
                    <template #header>{{ category }}</template>
                    <div class="category-info">
                      <p>题目数量: {{ questions.length }}</p>
                      <el-button type="primary" size="small" @click="startPracticeCategory(category)">
                        开始练习
                      </el-button>
                    </div>
                  </el-card>
                </el-col>
              </el-row>
            </div>

            <!-- 练习答题界面 -->
            <div v-else-if="practiceSession.active" class="practice-session">
              <el-progress :percentage="practiceSession.progress" :format="formatProgress"></el-progress>
              <div class="practice-question">
                <div class="question-header">
                  <el-tag>{{ practiceSession.currentQuestion.type }}</el-tag>
                  <el-tag type="warning">{{ practiceSession.currentQuestion.year }}年</el-tag>
                </div>
                <div class="question-content" v-html="renderLatex(practiceSession.currentQuestion.content)"></div>
                <el-input
                  v-model="practiceSession.userAnswer"
                  type="textarea"
                  :rows="4"
                  placeholder="请输入您的答案"
                  class="practice-answer-input"
                  :disabled="practiceSession.submitted"
                ></el-input>

                <!-- 答案反馈 -->
                <div v-if="practiceSession.submitted" class="answer-feedback" :class="practiceSession.lastAnswerCorrect ? 'correct' : 'wrong'">
                  <div class="feedback-icon">
                    <span v-if="practiceSession.lastAnswerCorrect" class="icon-correct">✓</span>
                    <span v-else class="icon-wrong">✗</span>
                  </div>
                  <div class="feedback-text">
                    <span v-if="practiceSession.lastAnswerCorrect">回答正确！</span>
                    <span v-else>回答错误</span>
                  </div>
                </div>

                <!-- 正确答案显示（答错时自动展开） -->
                <div v-if="practiceSession.submitted && !practiceSession.lastAnswerCorrect" class="answer-reveal">
                  <el-divider>正确答案</el-divider>
                  <div v-html="renderLatex(practiceSession.currentQuestion.answer)"></div>
                  <el-divider>解析</el-divider>
                  <div v-html="renderLatex(practiceSession.currentQuestion.analysis)"></div>
                </div>

                <!-- 操作按钮 -->
                <div class="question-actions">
                  <el-button @click="prevPracticeQuestion" :disabled="practiceSession.currentIndex === 0">
                    上一题
                  </el-button>
                  <el-button v-if="!practiceSession.submitted" @click="showPracticeAnswer" class="view-answer-btn">
                    查看答案
                  </el-button>
                  <el-button v-if="!practiceSession.submitted" type="primary" @click="submitPracticeAnswer">
                    提交答案
                  </el-button>
                  <el-button v-else-if="practiceSession.currentIndex < practiceSession.answers.length - 1" type="primary" @click="nextPracticeQuestion">
                    下一题
                  </el-button>
                  <el-button v-else type="success" @click="showPracticeResult">
                    查看结果
                  </el-button>
                  <!-- 添加到错题按钮（答错时显示） -->
                  <el-button 
                    v-if="practiceSession.submitted && !practiceSession.lastAnswerCorrect && !practiceSession.currentQuestion.addedToWrong" 
                    type="warning" 
                    :loading="practiceSession.addingToWrong"
                    @click="addCurrentToWrongNotes"
                  >
                    添加到错题
                  </el-button>
                  <el-button 
                    v-if="practiceSession.submitted && !practiceSession.lastAnswerCorrect && practiceSession.currentQuestion.addedToWrong" 
                    type="info" 
                    disabled
                  >
                    已添加
                  </el-button>
                </div>

                <!-- 答案提示（查看答案模式） -->
                <div v-if="practiceSession.showAnswerHint && !practiceSession.submitted" class="answer-hint">
                  <el-divider>答案提示</el-divider>
                  <div v-html="renderLatex(practiceSession.currentQuestion.answer)"></div>
                </div>
              </div>
            </div>

            <!-- 练习结果统计页面 -->
            <div v-else-if="practiceSession.showResult" class="practice-result">
              <div class="result-header">
                <h2>练习完成！</h2>
              </div>
              <div class="result-stats">
                <div class="stat-card">
                  <div class="stat-value">{{ practiceSession.result.total }}</div>
                  <div class="stat-label">总题数</div>
                </div>
                <div class="stat-card correct">
                  <div class="stat-value">{{ practiceSession.result.correct }}</div>
                  <div class="stat-label">答对</div>
                </div>
                <div class="stat-card wrong">
                  <div class="stat-value">{{ practiceSession.result.wrong }}</div>
                  <div class="stat-label">答错</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ practiceSession.result.accuracy }}%</div>
                  <div class="stat-label">正确率</div>
                </div>
                <div class="stat-card time">
                  <div class="stat-value">{{ practiceSession.result.timeUsed }}</div>
                  <div class="stat-label">用时</div>
                </div>
              </div>
              <div class="result-actions">
                <el-button type="warning" size="large" @click="addAllWrongToNotes" :loading="practiceSession.addingAllWrong" :disabled="practiceSession.result.wrong === 0">
                  一键添加错题
                </el-button>
                <el-button type="primary" size="large" @click="viewWrongQuestions">查看错题</el-button>
                <el-button type="info" size="large" @click="backToPracticeList">返回练习列表</el-button>
              </div>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 考前模拟 -->
        <el-tab-pane label="考前模拟" name="exam">
          <el-card>
            <template #header>
              <span>考前模拟测试</span>
            </template>
            <div v-if="!examSession.active">
              <el-alert type="info" :closable="false" style="margin-bottom:20px" v-if="!generatedExam.title">
                <template #title>请选择试卷年份和章节，点击生成试卷</template>
              </el-alert>
              
              <el-form inline>
                <el-form-item label="试卷年份">
                  <el-select v-model="examConfig.year" placeholder="全部年份" clearable>
                    <el-option label="2024年" :value="2024" />
                    <el-option label="2023年" :value="2023" />
                    <el-option label="2022年" :value="2022" />
                    <el-option label="2021年" :value="2021" />
                  </el-select>
                </el-form-item>
                <el-form-item label="章节">
                  <el-select v-model="examConfig.chapter" placeholder="全部章节" clearable>
                    <el-option label="极限" value="极限" />
                    <el-option label="导数" value="导数" />
                    <el-option label="微分方程" value="方程" />
                    <el-option label="线性代数" value="行列式" />
                    <el-option label="特征值" value="特征值" />
                  </el-select>
                </el-form-item>
                <el-form-item label="题目数量">
                  <el-input-number v-model="examConfig.count" :min="5" :max="15" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="generateExam">生成试卷</el-button>
                </el-form-item>
              </el-form>

              <el-divider></el-divider>

              <div class="exam-info" v-if="generatedExam.title">
                <h3>{{ generatedExam.title }}</h3>
                <p>总分: {{ generatedExam.total_score }}分 | 时间限制: {{ generatedExam.time_limit }}分钟</p>
                <el-button type="success" size="large" @click="startExam">开始作答</el-button>
              </div>
              
              <el-empty v-else description="请选择条件并点击生成试卷" :image-size="80"></el-empty>
            </div>

            <!-- 考试结果展示 -->
            <div v-else-if="examSession.result" class="exam-result">
              <el-card shadow="hover">
                <template #header>
                  <div class="result-header">
                    <span>考试结果</span>
                    <el-tag :type="examSession.result.levelType" size="large">{{ examSession.result.level }}</el-tag>
                  </div>
                </template>
                
                <!-- 得分展示 -->
                <div class="score-display">
                  <div class="score-circle" :class="'level-' + examSession.result.levelType">
                    <span class="score-number">{{ examSession.result.score }}</span>
                    <span class="score-label">分</span>
                  </div>
                </div>

                <!-- 统计信息 -->
                <el-row :gutter="20" class="result-stats">
                  <el-col :span="6">
                    <div class="stat-item">
                      <div class="stat-value">{{ examSession.result.total }}</div>
                      <div class="stat-label">总题数</div>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="stat-item correct">
                      <div class="stat-value">{{ examSession.result.correct }}</div>
                      <div class="stat-label">答对</div>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="stat-item wrong">
                      <div class="stat-value">{{ examSession.result.wrong }}</div>
                      <div class="stat-label">答错</div>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="stat-item">
                      <div class="stat-value">{{ examSession.result.timeUsed }}分钟</div>
                      <div class="stat-label">用时</div>
                    </div>
                  </el-col>
                </el-row>

                <!-- 错题解析 -->
                <div v-if="examSession.result.wrongQuestions && examSession.result.wrongQuestions.length > 0" class="wrong-questions-section">
                  <el-divider content-position="left">
                    <el-icon><WarningFilled /></el-icon>
                    错题解析 ({{ examSession.result.wrong }}道)
                  </el-divider>
                  <div v-for="wq in examSession.result.wrongQuestions" :key="wq.id" class="wrong-question-item">
                    <div class="question-header">
                      <el-tag type="danger">第{{ wq.id }}题</el-tag>
                      <el-tag>{{ wq.type }}</el-tag>
                    </div>
                    <div class="question-content" v-html="renderLatex(wq.content)"></div>
                    <div class="answer-comparison">
                      <div class="user-answer">
                        <span class="answer-label">你的答案：</span>
                        <span class="answer-value wrong">{{ wq.userAnswer || '（未作答）' }}</span>
                      </div>
                      <div class="correct-answer">
                        <span class="answer-label">正确答案：</span>
                        <span class="answer-value correct">{{ wq.correctAnswer }}</span>
                      </div>
                    </div>
                    <div v-if="wq.solution" class="solution">
                      <span class="solution-label">解析：</span>
                      <span v-html="renderLatex(wq.solution)"></span>
                    </div>
                  </div>
                </div>

                <!-- 操作按钮 -->
                <div class="result-actions">
                  <el-button type="primary" @click="generateExam">再来一组</el-button>
                  <el-button @click="examSession.result = null">查看试卷</el-button>
                </div>
              </el-card>
            </div>

            <!-- 考试答题界面 -->
            <div v-else class="exam-session">
              <div class="exam-header">
                <el-tag type="danger">考试中</el-tag>
                <el-tag>已用时: {{ examSession.timeUsed }}分钟</el-tag>
                <el-button type="warning" @click="submitExam">提交试卷</el-button>
              </div>
              <el-progress :percentage="examSession.progress" :format="formatProgress"></el-progress>
              <div class="exam-question" v-for="q in examSession.questions" :key="q.id">
                <div class="question-header">
                  <span class="question-number">{{ q.id }}.</span>
                  <el-tag>{{ q.type }}</el-tag>
                  <el-tag type="info">{{ q.score }}分</el-tag>
                </div>
                <div class="question-content" v-html="renderLatex(q.content)"></div>
                <el-input
                  v-model="examSession.answers[q.id - 1].answer"
                  type="textarea"
                  :rows="2"
                  :placeholder="'请输入答案'"
                ></el-input>
              </div>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 每日一练 -->
        <el-tab-pane label="每日一练" name="daily">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>每日一练</span>
                <el-tag type="success">{{ dailyPractice.date }}</el-tag>
              </div>
            </template>
            <div v-if="!dailyPractice.completed">
              <el-alert type="success" :closable="false" style="margin-bottom:20px">
                <template #title>坚持每日练习，提升解题能力！</template>
                完成每日一练，积累学习数据
              </el-alert>
              <div v-for="(q, i) in dailyPractice.questions" :key="i" class="daily-question">
                <div class="question-header">
                  <el-tag type="warning">{{ q.year }}年</el-tag>
                  <el-tag>{{ q.type }}</el-tag>
                  <el-tag type="info">{{ q.category }}</el-tag>
                </div>
                <div class="question-content" v-html="renderLatex(q.content)"></div>
                <el-input
                  v-model="dailyPractice.answers[i].answer"
                  type="textarea"
                  :rows="2"
                  placeholder="请输入答案"
                ></el-input>
              </div>
              <el-button type="primary" size="large" @click="submitDailyPractice" style="margin-top:20px">
                提交答案
              </el-button>
            </div>
            <div v-else class="daily-result">
              <el-result icon="success" :title="'得分: ' + dailyPractice.result.score + '分'">
                <template #sub-title>
                  正确 {{ dailyPractice.result.correct }} / {{ dailyPractice.result.total }} 题
                </template>
                <template #extra>
                  <el-button type="primary" @click="loadDailyPractice">再来一组</el-button>
                </template>
              </el-result>
            </div>
          </el-card>
        </el-tab-pane>

        <!-- 学习记录 -->
        <el-tab-pane label="学习记录" name="records">
          <el-card>
            <template #header>
              <div style="display:flex;justify-content:space-between;align-items:center">
                <span>学习记录与统计</span>
                <el-button size="small" type="primary" @click="refreshStudyData" :loading="recordsLoading">
                  <el-icon style="margin-right:4px"><Refresh /></el-icon>刷新
                </el-button>
              </div>
            </template>
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stat-box">
                  <div class="stat-number">{{ animatedStats.total_questions }}</div>
                  <div class="stat-text">累计做题</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-box correct">
                  <div class="stat-number">{{ animatedStats.correct_count }}</div>
                  <div class="stat-text">做对题数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-box wrong">
                  <div class="stat-number">{{ animatedStats.wrong_count }}</div>
                  <div class="stat-text">做错题数</div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="stat-box">
                  <div class="stat-number">{{ animatedStats.accuracy }}%</div>
                  <div class="stat-text">正确率</div>
                </div>
              </el-col>
            </el-row>
            <el-divider></el-divider>
            <div class="record-header">
              <h4>最近学习记录</h4>
              <div class="record-actions" v-if="studyRecords.length > 0">
                <el-button size="small" @click="toggleSelectAll" :type="selectedRecords.length === studyRecords.length ? 'primary' : ''">
                  {{ selectedRecords.length === studyRecords.length ? '取消全选' : '全选' }}
                </el-button>
                <el-button size="small" @click="batchDeleteRecords" :disabled="selectedRecords.length === 0" class="btn-delete">
                  批量删除
                </el-button>
                <el-button size="small" @click="clearAllRecords" type="danger" plain>清空全部</el-button>
              </div>
            </div>
            <el-table :data="studyRecords" style="width:100%" class="unified-table" @selection-change="handleSelectionChange">
              <el-table-column type="selection" width="55" />
              <el-table-column prop="timestamp" label="时间" width="180" />
              <el-table-column prop="knowledge_point" label="知识点" />
              <el-table-column prop="action" label="学习行为" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.action === 'practice' ? 'success' : 'info'" class="tag-practice">
                    {{ row.action === 'practice' ? '练习' : '查看' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="score" label="得分" width="80">
                <template #default="{ row }">
                  {{ row.score ? row.score + '%' : '-' }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="100">
                <template #default="scope">
                  <el-button size="small" class="btn-delete" @click="confirmDeleteRecord(scope.row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-tab-pane>
      </el-tabs>
    </el-container>

    <!-- 登录/注册对话框 - 现代科技风 -->
    <el-dialog v-model="showLoginDialog" :show-close="false" width="420px" :close-on-click-modal="false" class="auth-dialog" destroy-on-close>
      <div class="auth-container">
        <!-- 标题 -->
        <div class="auth-title-area">
          <div class="auth-icon-circle">
            <el-icon :size="28" color="#fff"><User /></el-icon>
          </div>
          <h2 class="auth-title">{{ loginTab === 'register' ? '创建账号' : '欢迎回来' }}</h2>
          <p class="auth-subtitle">{{ loginTab === 'register' ? '注册后开启智能学习之旅' : '登录继续学习' }}</p>
        </div>

        <!-- Tab 切换 -->
        <div class="auth-tabs">
          <span :class="['auth-tab', { active: loginTab === 'login' }]" @click="loginTab='login'">登录</span>
          <span class="auth-tab-divider">|</span>
          <span :class="['auth-tab', { active: loginTab === 'register' }]" @click="loginTab='register'">注册</span>
        </div>

        <!-- 登录表单 -->
        <el-form v-if="loginTab === 'login'" @submit.prevent="handleLogin" class="auth-form">
          <div class="auth-input-group">
            <el-input
              v-model="loginForm.username" placeholder="请输入用户名"
              :prefix-icon="User" size="large" class="auth-input"
              @keyup.enter="handleLogin"
            />
          </div>
          <div class="auth-input-group">
            <el-input
              v-model="loginForm.password" type="password" placeholder="请输入密码"
              :prefix-icon="Lock" size="large" class="auth-input" show-password
              @keyup.enter="handleLogin"
            />
          </div>
          <div class="auth-input-group">
            <el-button type="primary" native-type="submit" :loading="authLoading" class="auth-btn">
              登 录
            </el-button>
          </div>
        </el-form>

        <!-- 注册表单 -->
        <el-form v-else @submit.prevent="handleRegister" class="auth-form">
          <div class="auth-input-group">
            <el-input
              v-model="registerForm.username" placeholder="请输入用户名（2-20个字符）"
              :prefix-icon="User" size="large" class="auth-input"
            />
          </div>
          <div class="auth-input-group">
            <el-input
              v-model="registerForm.password" type="password" placeholder="请设置密码（至少4个字符）"
              :prefix-icon="Lock" size="large" class="auth-input" show-password
            />
          </div>
          <div class="auth-input-group">
            <el-input
              v-model="registerForm.confirmPassword" type="password" placeholder="请再次输入密码"
              :prefix-icon="Lock" size="large" class="auth-input" show-password
              @keyup.enter="handleRegister"
            />
          </div>
          <div class="auth-input-group">
            <el-button type="primary" native-type="submit" :loading="authLoading" class="auth-btn auth-btn-register">
              注 册
            </el-button>
          </div>
        </el-form>

        <!-- 底部链接 -->
        <div class="auth-footer">
          <span v-if="loginTab === 'login'" class="auth-footer-text">
            还没有账号？<span class="auth-footer-link" @click="loginTab='register'">立即注册</span>
          </span>
          <span v-else class="auth-footer-text">
            已有账号？<span class="auth-footer-link" @click="loginTab='login'">去登录</span>
          </span>
        </div>

        <!-- 关闭按钮 -->
        <div class="auth-close" @click="showLoginDialog = false">
          <span class="auth-close-icon">✕</span>
        </div>
      </div>
    </el-dialog>

    <!-- 节点详情弹窗 -->
    <el-dialog v-model="showNodeDetail" :title="nodeDetail.name + ' 详情'" width="600px" class="node-detail-dialog">
      <div v-if="nodeDetail.name" class="node-detail-content">
        <el-descriptions :column="2" border class="node-info-table">
          <el-descriptions-item label="知识点">
            <span class="knowledge-tag">{{ nodeDetail.name }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="分类">
            <el-tag :type="getCategoryTagType(nodeDetail.category)">{{ nodeDetail.category }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="难度等级">
            <el-rate v-model="nodeDetail.difficulty" disabled :max="4" style="display:inline-block"></el-rate>
          </el-descriptions-item>
          <el-descriptions-item label="近10年考频">
            <span class="frequency-tag">{{ nodeDetail.frequency || 0 }} 次</span>
          </el-descriptions-item>
          <el-descriptions-item label="描述" :span="2">{{ nodeDetail.description }}</el-descriptions-item>
          <el-descriptions-item label="核心公式" :span="2" v-if="nodeDetail.formula" class="formula-cell">
            <code class="formula-display" v-html="renderLatex(nodeDetail.formula)"></code>
          </el-descriptions-item>
        </el-descriptions>
        
        <el-row :gutter="15" style="margin-top:20px" v-if="nodeDetail.prerequisites?.length || nodeDetail.successors?.length">
          <el-col :span="12" v-if="nodeDetail.prerequisites && nodeDetail.prerequisites.length > 0">
            <el-card shadow="hover" class="detail-card">
              <template #header>前置知识点</template>
              <div v-for="p in nodeDetail.prerequisites" :key="p" class="detail-item">
                <el-tag size="small">{{ p }}</el-tag>
              </div>
            </el-card>
          </el-col>
          <el-col :span="12" v-if="nodeDetail.successors && nodeDetail.successors.length > 0">
            <el-card shadow="hover" class="detail-card">
              <template #header>后续知识点</template>
              <div v-for="s in nodeDetail.successors" :key="s" class="detail-item">
                <el-tag size="small" type="success">{{ s }}</el-tag>
              </div>
            </el-card>
          </el-col>
        </el-row>
        
        <!-- 关联真题 -->
        <div v-if="nodeDetail.related_questions && nodeDetail.related_questions.length > 0" style="margin-top:20px">
          <h4 class="section-title">历年真题</h4>
          <div ref="examCardsRef" class="exam-cards-container">
            <el-card v-for="(q, idx) in nodeDetail.related_questions" :key="idx" class="exam-card" shadow="never">
              <template #header>
                <span class="exam-card-title">{{ q.year }} 年真题 - {{ q.type }}</span>
              </template>
              <div class="exam-content" v-html="renderLatex(q.content)"></div>
              <div class="exam-answer">
                <el-button size="small" class="btn-answer" @click="toggleAnswer(q)">
                  {{ q.showAnswer ? '隐藏答案' : '查看答案' }}
                </el-button>
              </div>
              <div v-if="q.showAnswer" class="exam-detail">
                <div><strong>答案:</strong> <span v-html="renderLatex(q.answer)"></span></div>
                <div><strong>解析:</strong> <span v-html="renderLatex(q.analysis)"></span></div>
              </div>
            </el-card>
          </div>
        </div>
        
        <div class="dialog-actions" style="margin-top:20px;text-align:right">
          <el-button type="primary" @click="addToPath(nodeDetail.name)">加入学习路径</el-button>
          <el-button @click="showNodeDetail = false">关闭</el-button>
        </div>
      </div>
    </el-dialog>

    <!-- 章节详情弹窗 -->
    <el-dialog v-model="showChapterDetail" :title="selectedChapter?.category + ' 详情'" width="800px">
      <el-table :data="chapterKnowledgePoints" style="width: 100%">
        <el-table-column prop="name" label="知识点" width="180"></el-table-column>
        <el-table-column prop="category" label="分类" width="80"></el-table-column>
        <el-table-column prop="difficulty" label="难度" width="80">
          <template #default="scope">
            <el-tag :type="getDifficultyType(scope.row.difficulty)">{{ scope.row.difficulty }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="frequency" label="考频" width="80">
          <template #default="scope">
            <el-tag type="warning">{{ scope.row.frequency || 0 }}次</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述"></el-table-column>
      </el-table>
    </el-dialog>

    <!-- 添加错题弹窗 -->
    <el-dialog v-model="showAddWrong" title="添加错题" width="600px">
      <el-form :model="newWrongNote" label-width="100px">
        <el-form-item label="题目">
          <el-input v-model="newWrongNote.question" type="textarea" rows="3" placeholder="请输入题目内容"></el-input>
        </el-form-item>
        <el-form-item label="涉及知识点">
          <el-select v-model="newWrongNote.knowledge_point" placeholder="选择知识点" filterable style="width: 100%">
            <el-option v-for="node in nodes" :key="node.name" :label="node.name" :value="node.name">
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="错误类型">
          <el-select v-model="newWrongNote.error_type" placeholder="选择错误类型" style="width: 100%">
            <el-option label="计算错误" value="计算错误"></el-option>
            <el-option label="概念理解错误" value="概念理解错误"></el-option>
            <el-option label="审题错误" value="审题错误"></el-option>
            <el-option label="方法选择错误" value="方法选择错误"></el-option>
            <el-option label="粗心大意" value="粗心大意"></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="正确答案">
          <el-input v-model="newWrongNote.correct_answer" type="textarea" rows="2" placeholder="请输入正确答案"></el-input>
        </el-form-item>
        <el-form-item label="错误解析">
          <el-input v-model="newWrongNote.explanation" type="textarea" rows="2" placeholder="请输入错误原因解析"></el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddWrong = false">取消</el-button>
        <el-button type="primary" @click="addWrongNote">确定</el-button>
      </template>
    </el-dialog>

    <!-- 错题详情弹窗 -->
    <el-dialog v-model="showWrongDetail" title="错题详情" width="600px">
      <div v-if="wrongDetail.question">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="题目">
            <span v-html="renderLatex(wrongDetail.question)"></span>
          </el-descriptions-item>
          <el-descriptions-item label="涉及知识点">
            <el-tag type="primary">{{ wrongDetail.knowledge_point }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="错误类型">
            <el-tag :type="getErrorTypeTag(wrongDetail.error_type)">{{ wrongDetail.error_type }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="正确答案">
            <span v-html="renderLatex(wrongDetail.correct_answer)"></span>
          </el-descriptions-item>
          <el-descriptions-item label="错误解析">
            <span v-html="renderLatex(wrongDetail.explanation)"></span>
          </el-descriptions-item>
          <el-descriptions-item label="添加时间">{{ wrongDetail.created_at }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:20px;text-align:right">
          <el-button type="primary" @click="addToPath(wrongDetail.knowledge_point)">加入学习路径</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, computed } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'
import { ElMessage, ElMessageBox } from 'element-plus'
import { TrendCharts, WarningFilled, User, Lock, UserFilled, Calendar, Clock, Refresh } from '@element-plus/icons-vue'

// 状态变量
const activeTab = ref('graph')
const graphChart = ref(null)
const radarChart = ref(null)
const weakBarChart = ref(null)
let chartInstance = null

// ========== 认证状态 ==========
const currentUser = ref(localStorage.getItem('username') || '')
const authToken = ref(localStorage.getItem('token') || '')
const showLoginDialog = ref(false)
const loginTab = ref('login')
const authLoading = ref(false)
const loginForm = ref({ username: '', password: '' })
const registerForm = ref({ username: '', password: '', confirmPassword: '' })

// 设置 axios 请求拦截器，自动携带 token
axios.interceptors.request.use(config => {
  if (authToken.value) {
    config.headers.Authorization = `Bearer ${authToken.value}`
  }
  return config
})

const handleLogin = async () => {
  if (!loginForm.value.username || !loginForm.value.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  authLoading.value = true
  try {
    const res = await axios.post('/api/auth/login', loginForm.value)
    authToken.value = res.data.token
    currentUser.value = res.data.user
    localStorage.setItem('token', res.data.token)
    localStorage.setItem('username', res.data.user)
    showLoginDialog.value = false
    loginForm.value = { username: '', password: '' }
    ElMessage.success(`欢迎回来，${res.data.user}！`)
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '登录失败')
  } finally {
    authLoading.value = false
  }
}

const handleRegister = async () => {
  if (!registerForm.value.username || !registerForm.value.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  if (registerForm.value.password !== registerForm.value.confirmPassword) {
    ElMessage.warning('两次密码不一致')
    return
  }
  authLoading.value = true
  try {
    const res = await axios.post('/api/auth/register', {
      username: registerForm.value.username,
      password: registerForm.value.password,
      confirm_password: registerForm.value.confirmPassword
    })
    authToken.value = res.data.token
    currentUser.value = res.data.user
    localStorage.setItem('token', res.data.token)
    localStorage.setItem('username', res.data.user)
    showLoginDialog.value = false
    registerForm.value = { username: '', password: '', confirmPassword: '' }
    ElMessage.success('注册成功！')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '注册失败')
  } finally {
    authLoading.value = false
  }
}

const logout = async () => {
  try {
    await axios.post('/api/auth/logout')
  } catch (e) { /* ignore */ }
  authToken.value = ''
  currentUser.value = ''
  localStorage.removeItem('token')
  localStorage.removeItem('username')
  ElMessage.success('已退出登录')
}

// ========== 顶部数据卡片 ==========
const TARGET_STUDENTS = 1286
const animatedStudentCount = ref(0)
const countdownText = ref('')
const currentTimeText = ref('')
const WEEK_NAMES = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
const EXAM_DATE = new Date('2026-12-20T08:30:00')

// 学生人数滚动动画
function startCounterAnimation() {
  const duration = 2000
  const startTime = performance.now()
  function step(currentTime) {
    const elapsed = currentTime - startTime
    const progress = Math.min(elapsed / duration, 1)
    // easeOutCubic
    const eased = 1 - Math.pow(1 - progress, 3)
    animatedStudentCount.value = Math.floor(eased * TARGET_STUDENTS)
    if (progress < 1) requestAnimationFrame(step)
  }
  requestAnimationFrame(step)
}

// 考研倒计时
function updateCountdown() {
  const now = new Date()
  const diff = EXAM_DATE.getTime() - now.getTime()
  if (diff <= 0) { countdownText.value = '考研已开始！'; return }
  const totalSeconds = Math.floor(diff / 1000)
  const d = Math.floor(totalSeconds / 86400)
  const h = Math.floor((totalSeconds % 86400) / 3600)
  const m = Math.floor((totalSeconds % 3600) / 60)
  const s = totalSeconds % 60
  countdownText.value = `${d}天 ${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`
}

// 实时时钟
function updateClock() {
  const now = new Date()
  const y = now.getFullYear()
  const mo = String(now.getMonth() + 1).padStart(2, '0')
  const d = String(now.getDate()).padStart(2, '0')
  const h = String(now.getHours()).padStart(2, '0')
  const mi = String(now.getMinutes()).padStart(2, '0')
  const s = String(now.getSeconds()).padStart(2, '0')
  const wShort = WEEK_NAMES[now.getDay()].replace('星期', '周')
  currentTimeText.value = `${y}-${mo}-${d} ${wShort} ${h}:${mi}:${s}`
}

// ========== 加载状态 ==========
const initLoading = ref(false)
const graphLoading = ref(false)
const pathLoading = ref(false)
const queryLoading = ref(false)
const recommendLoading = ref(false)

// 数据
const stats = ref({ totalNodes: 0, totalEdges: 0, examCount: 0, formulaCount: 0, masteryRate: 0 })
const nodes = ref([])
const chapters = ref([])
const learningPath = ref([])
const wrongNotes = ref([])
const weakPoints = ref([])
const recommendations = ref([])
const queryResult = ref({})
const nodeDetail = ref({})
const chapterKnowledgePoints = ref([])

// 表单
const targetNode = ref('')
const queryNode = ref('')
const showChapterDetail = ref(false)
const selectedChapter = ref('')
const showAddWrong = ref(false)
const showNodeDetail = ref(false)

// 节点类型过滤状态
const showKnowledge = ref(true)

// ========== 智能问答状态 ==========
const chatHistory = ref([
  { role: 'assistant', content: '您好！我是考研数学二智能助教。可以帮您解答数学问题，也可以为您提供学习建议。请问有什么可以帮您的？' }
])
const userQuestion = ref('')
const chatLoading = ref(false)
const chatMessages = ref(null)

// ========== 真题练习状态 ==========
const practiceQuestions = ref({})
const selectedPracticeCategory = ref('')
const practiceSession = ref({
  active: false,
  currentIndex: 0,
  currentQuestion: {},
  userAnswer: '',
  showAnswer: false,
  showAnswerHint: false,
  submitted: false,
  lastAnswerCorrect: false,
  answers: [],
  progress: 0,
  showResult: false,
  addingToWrong: false,
  addingAllWrong: false,
  result: {
    total: 0,
    correct: 0,
    wrong: 0,
    accuracy: 0,
    timeUsed: '0分0秒',
    wrongQuestionIds: []
  },
  startTime: null,
  currentCategory: ''
})

// ========== 考前模拟状态 ==========
const examConfig = ref({ year: null, chapter: '', count: 10 })
const generatedExam = ref({ title: '', questions: [], total_score: 0, time_limit: 0 })
const examSession = ref({
  active: false,
  questions: [],
  answers: [],
  timeUsed: 0,
  progress: 0,
  result: null  // 考试结果
})
let examTimer = null

// ========== 每日一练状态 ==========
const dailyPractice = ref({
  date: '',
  questions: [],
  answers: [],
  completed: false,
  result: {}
})

// ========== 学习记录状态 ==========
const studyStats = ref({ total_questions: 0, correct_count: 0, wrong_count: 0, accuracy: 0 })
const animatedStats = ref({ total_questions: 0, correct_count: 0, wrong_count: 0, accuracy: 0 })
const recordsLoading = ref(false)
let statsAnimationId = null
const studyRecords = ref([])
const selectedRecords = ref([])
const showExam = ref(false)
const showFormula = ref(false)
const showType = ref(false)

const showWrongDetail = ref(false)
const wrongDetail = ref({})
const newWrongNote = ref({ question: '', knowledge_point: '', error_type: '', correct_answer: '', explanation: '' })

// 计算属性
const pathProgress = computed(() => {
  if (learningPath.value.length === 0) return 0
  const completed = learningPath.value.filter(p => p.completed).length
  return Math.round(completed / learningPath.value.length * 100)
})
const completedSteps = computed(() => learningPath.value.filter(p => p.completed).length)

// 初始化知识图谱
const initMath2Graph = async () => {
  initLoading.value = true
  try {
    const res = await axios.post('/api/knowledge/init-math2')
    if (res.data.status === 'success') {
      ElMessage.success('知识图谱初始化成功')
      loadGraphData()
      loadChapters()
    } else {
      ElMessage.error(res.data.message || '初始化失败')
    }
  } catch (error) {
    ElMessage.error('初始化失败: ' + error.message)
  } finally {
    initLoading.value = false
  }
}

// 加载图谱数据
const loadGraphData = async () => {
  graphLoading.value = true
  try {
    const res = await axios.get('/api/knowledge/graph')
    const data = res.data
    const nodesData = data.nodes || []
    nodes.value = nodesData

    // 保存原始数据用于过滤
    originalNodes = JSON.parse(JSON.stringify(data.nodes || []))
    originalLinks = JSON.parse(JSON.stringify(data.links || []))

    // 统计各类型数量
    const examCount = nodesData.filter(n => n.category === '真题').length
    const formulaCount = nodesData.filter(n => n.category === '公式').length

    // 获取题库中的真题数量
    let dbExamCount = 0
    try {
      const examRes = await axios.get('/api/knowledge/exams')
      dbExamCount = (examRes.data.data || []).length
    } catch (e) {
      console.warn('获取题库真题数量失败:', e)
    }

    stats.value = {
      totalNodes: nodesData.length,
      totalEdges: (data.links || []).length,
      examCount: dbExamCount || examCount,
      formulaCount,
      masteryRate: Math.round(65 + Math.random() * 25)
    }
    
    // 重置所有开关为默认状态
    showKnowledge.value = true
    showExam.value = false
    showFormula.value = false
    showType.value = false
    selectedChapter.value = ''
    currentZoomLevel = 1.0
    
    // 重新渲染图谱
    renderGraph(data, true)
    
    // 确保图表大小正确，然后应用开关筛选
    nextTick(() => {
      if (chartInstance && !chartInstance.isDisposed()) {
        chartInstance.resize()
      }
      // 初始化后立即应用开关筛选状态
      filterGraph()
    })
  } catch (error) {
    ElMessage.error('加载失败: ' + error.message)
  } finally {
    graphLoading.value = false
  }
}

// 章节映射
const chapterMap = {
  '函数': '函数极限连续', '极限': '函数极限连续', '连续': '函数极限连续',
  '数列': '函数极限连续', '导数': '一元函数微分学', '微分': '一元函数微分学',
  '积分': '一元函数积分学', '不定积分': '一元函数积分学', '定积分': '一元函数积分学',
  '多元': '多元函数微分学', '偏导': '多元函数微分学', '全微分': '多元函数微分学',
  '极值': '多元函数微分学', '二重积分': '多元函数微分学',
  '微分方程': '常微分方程', '方程': '常微分方程',
  '行列式': '线性代数', '矩阵': '线性代数', '向量': '线性代数',
  '线性': '线性代数', '特征值': '线性代数', '二次型': '线性代数'
}

// 加载章节
const loadChapters = async () => {
  try {
    const res = await axios.get('/api/knowledge/chapters')
    chapters.value = res.data.chapters || []
  } catch (error) {
    console.error('加载章节失败:', error)
  }
}

// ========== 智能问答函数 ==========
const sendQuestion = async () => {
  if (!userQuestion.value.trim()) return

  const question = userQuestion.value
  chatHistory.value.push({ role: 'user', content: question })
  userQuestion.value = ''
  chatLoading.value = true

  try {
    console.log('发送问题:', question)
    const res = await axios.post('/api/ai/chat', { question })
    console.log('收到响应:', res.data)
    if (res.data && res.data.data && res.data.data.answer) {
      chatHistory.value.push({ role: 'assistant', content: res.data.data.answer })
    } else {
      chatHistory.value.push({ role: 'assistant', content: '抱歉，我暂时无法回答这个问题。请稍后再试。' })
    }
  } catch (error) {
    console.error('智能问答错误:', error)
    const errorMsg = error.response?.data?.detail || error.message || '网络错误，请检查后端服务是否启动'
    chatHistory.value.push({ role: 'assistant', content: `抱歉，发生了错误：${errorMsg}` })
  } finally {
    chatLoading.value = false
    // 滚动到底部
    nextTick(() => {
      if (chatMessages.value) {
        chatMessages.value.scrollTop = chatMessages.value.scrollHeight
      }
    })
  }
}

// ========== 真题练习函数 ==========
const loadPracticeQuestions = async () => {
  try {
    const res = await axios.get('/api/knowledge/exams')
    const allExams = res.data.data || []
    // 按分类整理，并适配字段名
    const categorized = {}
    allExams.forEach(q => {
      // 兼容新旧字段名
      const question = {
        ...q,
        type: q.type || q.question_type || '解答题',
        year: q.year
      }
      const cat = q.category || '其他'
      if (!categorized[cat]) categorized[cat] = []
      categorized[cat].push(question)
    })
    practiceQuestions.value = categorized
  } catch (error) {
    console.error('加载真题失败:', error)
  }
}

const startPractice = () => {
  loadPracticeQuestions()
}

const startPracticeCategory = (category) => {
  const questions = practiceQuestions.value[category] || []
  if (questions.length === 0) return

  practiceSession.value = {
    active: true,
    currentIndex: 0,
    currentQuestion: { ...questions[0], addedToWrong: false },
    userAnswer: '',
    showAnswer: false,
    showAnswerHint: false,
    submitted: false,
    lastAnswerCorrect: false,
    answers: questions.map(q => ({ question_id: q.id, answer: '', isCorrect: false, question: q, addedToWrong: false })),
    progress: 0,
    showResult: false,
    addingToWrong: false,
    addingAllWrong: false,
    result: {
      total: questions.length,
      correct: 0,
      wrong: 0,
      accuracy: 0,
      timeUsed: '0分0秒',
      wrongQuestionIds: []
    },
    startTime: Date.now(),
    currentCategory: category,
    allQuestions: questions
  }
}

const showPracticeAnswer = () => {
  practiceSession.value.showAnswerHint = true
}

const submitPracticeAnswer = () => {
  // 空答案校验
  if (!practiceSession.value.userAnswer || !practiceSession.value.userAnswer.trim()) {
    ElMessage.warning('请输入您的答案')
    return
  }

  // 保存答案
  const idx = practiceSession.value.currentIndex
  practiceSession.value.answers[idx].answer = practiceSession.value.userAnswer

  // 判断对错
  const q = practiceSession.value.currentQuestion
  const userAns = practiceSession.value.userAnswer.trim().toLowerCase()
  const correctAns = String(q.answer || '').trim().toLowerCase()
  const isCorrect = userAns === correctAns

  // 更新答案记录
  practiceSession.value.answers[idx].isCorrect = isCorrect

  // 记录学习
  axios.post('/api/study/record', {
    knowledge_point: q.category,
    action: 'practice',
    score: isCorrect ? 100 : 0
  }).then(() => loadStudyStats()).catch(() => {})

  // 设置提交状态和答案反馈
  practiceSession.value.submitted = true
  practiceSession.value.lastAnswerCorrect = isCorrect
  practiceSession.value.showAnswer = true
}

const nextPracticeQuestion = () => {
  if (practiceSession.value.currentIndex < practiceSession.value.answers.length - 1) {
    practiceSession.value.currentIndex++
    const questions = practiceSession.value.allQuestions
    practiceSession.value.currentQuestion = questions[practiceSession.value.currentIndex]
    practiceSession.value.userAnswer = practiceSession.value.answers[practiceSession.value.currentIndex].answer || ''
    practiceSession.value.showAnswer = false
    practiceSession.value.showAnswerHint = false
    practiceSession.value.submitted = false
    practiceSession.value.lastAnswerCorrect = false
    practiceSession.value.progress = Math.round((practiceSession.value.currentIndex + 1) / practiceSession.value.answers.length * 100)
  }
}

const prevPracticeQuestion = () => {
  if (practiceSession.value.currentIndex > 0) {
    practiceSession.value.currentIndex--
    const questions = practiceSession.value.allQuestions
    practiceSession.value.currentQuestion = questions[practiceSession.value.currentIndex]
    practiceSession.value.userAnswer = practiceSession.value.answers[practiceSession.value.currentIndex].answer || ''
    practiceSession.value.showAnswer = false
    practiceSession.value.showAnswerHint = false
    practiceSession.value.submitted = practiceSession.value.answers[practiceSession.value.currentIndex].answer ? true : false
    practiceSession.value.lastAnswerCorrect = practiceSession.value.answers[practiceSession.value.currentIndex].isCorrect
    practiceSession.value.progress = Math.round((practiceSession.value.currentIndex + 1) / practiceSession.value.answers.length * 100)
  }
}

const calculateTimeUsed = () => {
  if (!practiceSession.value.startTime) return '0分0秒'
  const elapsed = Math.floor((Date.now() - practiceSession.value.startTime) / 1000)
  const minutes = Math.floor(elapsed / 60)
  const seconds = elapsed % 60
  return `${minutes}分${seconds}秒`
}

const showPracticeResult = () => {
  const total = practiceSession.value.answers.length
  const correct = practiceSession.value.answers.filter(a => a.isCorrect).length
  const wrong = total - correct
  const accuracy = total > 0 ? Math.round(correct / total * 100) : 0
  const wrongQuestionIds = practiceSession.value.answers.filter(a => !a.isCorrect).map(a => a.question_id)

  practiceSession.value.result = {
    total,
    correct,
    wrong,
    accuracy,
    timeUsed: calculateTimeUsed(),
    wrongQuestionIds
  }

  practiceSession.value.showResult = true
  practiceSession.value.active = false
}

const viewWrongQuestions = () => {
  // 跳转到错题管理页面
  activeTab.value = 'wrong'
  // 重置练习会话
  practiceSession.value = {
    active: false,
    currentIndex: 0,
    currentQuestion: {},
    userAnswer: '',
    showAnswer: false,
    showAnswerHint: false,
    submitted: false,
    lastAnswerCorrect: false,
    answers: [],
    progress: 0,
    showResult: false,
    addingToWrong: false,
    addingAllWrong: false,
    result: { total: 0, correct: 0, wrong: 0, accuracy: 0, timeUsed: '0分0秒', wrongQuestionIds: [] },
    startTime: null,
    currentCategory: ''
  }
  ElMessage.info('本次练习的错题已记录，可前往"错题管理"查看')
}

// 添加当前错题到错题本
const addCurrentToWrongNotes = async () => {
  const q = practiceSession.value.currentQuestion
  if (!q || practiceSession.value.lastAnswerCorrect) return

  // 检查是否已添加
  const idx = practiceSession.value.currentIndex
  if (practiceSession.value.answers[idx].addedToWrong) {
    ElMessage.info('本题已添加到错题本')
    return
  }

  practiceSession.value.addingToWrong = true

  try {
    const wrongNoteData = {
      question: q.content || q.question || '',
      knowledge_point: q.category || practiceSession.value.currentCategory || '',
      error_type: '练习错误',
      correct_answer: q.answer || '',
      explanation: q.analysis || '',
      user_answer: practiceSession.value.userAnswer || '',
      source: 'practice',
      question_id: q.id,
      category: q.category || practiceSession.value.currentCategory || ''
    }

    const res = await axios.post('/api/wrong-notes', wrongNoteData)
    console.log('添加错题成功:', res.data)

    // 检查是否已存在
    if (res.data && res.data.status === 'exists') {
      ElMessage.info('本题已在错题本中')
      practiceSession.value.answers[idx].addedToWrong = true
      practiceSession.value.currentQuestion = { ...practiceSession.value.currentQuestion, addedToWrong: true }
      return
    }

    // 标记为已添加
    practiceSession.value.answers[idx].addedToWrong = true
    practiceSession.value.currentQuestion = { ...practiceSession.value.currentQuestion, addedToWrong: true }

    ElMessage.success('已添加到错题本')
    loadWrongNotes()
  } catch (error) {
    console.error('添加错题失败:', error)
    const errorMsg = error.response?.data?.message || '添加失败，请重试'
    ElMessage.error(errorMsg)
  } finally {
    practiceSession.value.addingToWrong = false
  }
}

// 一键添加所有错题到错题本
const addAllWrongToNotes = async () => {
  const wrongAnswers = practiceSession.value.answers.filter(a => !a.isCorrect && !a.addedToWrong)

  if (wrongAnswers.length === 0) {
    ElMessage.info('没有需要添加的错题')
    return
  }

  practiceSession.value.addingAllWrong = true
  let addedCount = 0
  let skippedCount = 0
  let failedCount = 0

  try {
    for (const answer of wrongAnswers) {
      const q = answer.question
      try {
        const wrongNoteData = {
          question: q.content || q.question || '',
          knowledge_point: q.category || practiceSession.value.currentCategory || '',
          error_type: '练习错误',
          correct_answer: q.answer || '',
          explanation: q.analysis || '',
          user_answer: answer.answer || '',
          source: 'practice',
          question_id: q.id,
          category: q.category || practiceSession.value.currentCategory || ''
        }

        const res = await axios.post('/api/wrong-notes', wrongNoteData)

        // 检查是否已存在
        if (res.data && res.data.status === 'exists') {
          skippedCount++
          answer.addedToWrong = true
        } else {
          answer.addedToWrong = true
          addedCount++
        }
      } catch (error) {
        console.error('添加错题失败:', error)
        failedCount++
      }
    }

    if (addedCount > 0) {
      loadWrongNotes()
    }

    if (addedCount > 0) {
      ElMessage.success(`已添加 ${addedCount} 道错题到错题本`)
    }
    if (skippedCount > 0) {
      ElMessage.info(`${skippedCount} 道题目前已在错题本中`)
    }
    if (failedCount > 0) {
      ElMessage.warning(`${failedCount} 道错题添加失败，请重试`)
    }
  } finally {
    practiceSession.value.addingAllWrong = false
  }
}

const backToPracticeList = () => {
  selectedPracticeCategory.value = ''  // 清除选中的分类
  practiceSession.value = {
    active: false,
    currentIndex: 0,
    currentQuestion: {},
    userAnswer: '',
    showAnswer: false,
    showAnswerHint: false,
    submitted: false,
    lastAnswerCorrect: false,
    answers: [],
    progress: 0,
    showResult: false,
    addingToWrong: false,
    addingAllWrong: false,
    result: { total: 0, correct: 0, wrong: 0, accuracy: 0, timeUsed: '0分0秒', wrongQuestionIds: [] },
    startTime: null,
    currentCategory: ''
  }
}

// ========== 考前模拟函数 ==========
const generateExam = async () => {
  try {
    const res = await axios.get('/api/exam/generate', {
      params: {
        year: examConfig.value.year,
        chapter: examConfig.value.chapter,
        count: examConfig.value.count
      }
    })
    generatedExam.value = res.data.data
  } catch (error) {
    ElMessage.error('生成试卷失败')
  }
}

const startExam = () => {
  examSession.value = {
    active: true,
    questions: generatedExam.value.questions,
    answers: generatedExam.value.questions.map(q => ({ question_id: q.id, answer: '' })),
    timeUsed: 0,
    progress: 0
  }
  // 启动计时器
  examTimer = setInterval(() => {
    examSession.value.timeUsed++
  }, 60000)
}

const submitExam = async () => {
  if (examTimer) clearInterval(examTimer)

  // ========== 1. 空答案校验 ==========
  const unanswered = []
  examSession.value.questions.forEach((q, index) => {
    const userAnswer = examSession.value.answers[index]?.answer?.trim()
    if (!userAnswer) {
      unanswered.push(index + 1)  // 题目编号从1开始
    }
  })

  if (unanswered.length > 0) {
    ElMessage.warning(`第 ${unanswered.join(', ')} 题还未作答，请完成后再提交`)
    // 滚动到第一道未作答的题目
    nextTick(() => {
      const questionElements = document.querySelectorAll('.exam-question')
      if (questionElements[unanswered[0] - 1]) {
        questionElements[unanswered[0] - 1].scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    })
    // 重启计时器
    examTimer = setInterval(() => {
      examSession.value.timeUsed++
    }, 60000)
    return
  }

  // ========== 2. 正确评分逻辑 ==========
  let correctCount = 0
  const wrongQuestions = []
  
  examSession.value.questions.forEach((q, index) => {
    const userAnswer = String(examSession.value.answers[index]?.answer || '').trim().toLowerCase()
    const correctAnswer = String(q.answer || '').trim().toLowerCase()
    
    // 严格判题：剔除过短/空答案，只做精确匹配
    const isCorrect = userAnswer.length >= 2 && (
      userAnswer === correctAnswer ||
      userAnswer === correctAnswer.replace(/[\$\\{}]/g, '').trim()
    )
    
    if (isCorrect) {
      correctCount++
    } else {
      wrongQuestions.push({
        ...q,
        userAnswer: examSession.value.answers[index]?.answer,
        correctAnswer: q.answer
      })
    }
  })

  // 计算得分：按比例计算，总分100分
  const totalQuestions = examSession.value.questions.length
  const finalScore = Math.round((correctCount / totalQuestions) * 100)

  // ========== 3. 构建结果对象 ==========
  const result = {
    score: finalScore,
    total: totalQuestions,
    correct: correctCount,
    wrong: totalQuestions - correctCount,
    accuracy: Math.round((correctCount / totalQuestions) * 100),
    timeUsed: examSession.value.timeUsed,
    wrongQuestions: wrongQuestions,
    // 等级评价
    level: finalScore >= 90 ? '优秀！' : 
           finalScore >= 70 ? '良好' : 
           finalScore >= 60 ? '及格' : '不及格',
    levelType: finalScore >= 90 ? 'success' : 
                finalScore >= 70 ? 'primary' : 
                finalScore >= 60 ? 'warning' : 'danger'
  }

  // 保存结果用于展示
  examSession.value.result = result

  // ========== 4. 尝试提交到后端（不阻塞前端展示） ==========
  try {
    await axios.post('/api/practice/submit', {
      session_type: 'exam',
      questions: examSession.value.questions,
      answers: examSession.value.answers,
      time_used: examSession.value.timeUsed,
      result: result
    })
  } catch (error) {
    console.error('提交考试记录失败:', error)
  }

  // 关闭答题界面，显示结果
  examSession.value.active = false
  // 刷新统计数据
  loadStudyStats()
}

const formatProgress = (percentage) => `${percentage}%`

// ========== 每日一练函数 ==========
const loadDailyPractice = async () => {
  try {
    const res = await axios.get('/api/daily/practice')
    const data = res.data.data
    dailyPractice.value = {
      date: data.date,
      questions: data.questions,
      answers: data.questions.map(q => ({ question_id: q.id, answer: '', is_correct: false })),
      completed: false,
      result: {}
    }
  } catch (error) {
    console.error('加载每日一练失败:', error)
  }
}

const submitDailyPractice = async () => {
  // 严格判题：用户答案与标准答案精确匹配才算正确
  dailyPractice.value.questions.forEach((q, i) => {
    const userAns = dailyPractice.value.answers[i].answer.trim().toLowerCase()
    const correctAns = String(q.answer || '').trim().toLowerCase()
    dailyPractice.value.answers[i].is_correct = userAns.length >= 2 && (
      userAns === correctAns ||
      userAns === correctAns.replace(/[\$\\{}]/g, '').trim()
    )
  })

  try {
    const res = await axios.post('/api/daily/submit', {
      answers: dailyPractice.value.answers
    })
    dailyPractice.value.result = res.data.data
    dailyPractice.value.completed = true

    // 记录学习
    dailyPractice.value.answers.forEach((ans, i) => {
      axios.post('/api/study/record', {
        knowledge_point: dailyPractice.value.questions[i].category,
        action: 'practice',
        score: ans.is_correct ? 100 : 0
      })
    })
    // 延迟刷新统计数据
    setTimeout(() => loadStudyStats(), 500)
  } catch (error) {
    ElMessage.error('提交失败')
  }
}

// ========== 学习记录函数 ==========
const refreshStudyData = async () => {
  recordsLoading.value = true
  await Promise.all([loadStudyStats(), loadStudyRecords()])
  recordsLoading.value = false
}

const loadStudyStats = async () => {
  try {
    const res = await axios.get('/api/study/stats')
    const newData = res.data.data
    studyStats.value = newData
    // 触发数字滚动动画
    animateStudyStats(newData)
  } catch (error) {
    console.error('加载学习统计失败:', error)
  }
}

// 学习统计数字滚动动画
const animateStudyStats = (target) => {
  if (statsAnimationId) cancelAnimationFrame(statsAnimationId)
  const start = { ...animatedStats.value }
  const duration = 1000
  const startTime = performance.now()
  function step(currentTime) {
    const elapsed = currentTime - startTime
    const progress = Math.min(elapsed / duration, 1)
    const eased = 1 - Math.pow(1 - progress, 3)
    animatedStats.value = {
      total_questions: Math.floor(start.total_questions + (target.total_questions - start.total_questions) * eased),
      correct_count: Math.floor(start.correct_count + (target.correct_count - start.correct_count) * eased),
      wrong_count: Math.floor(start.wrong_count + (target.wrong_count - start.wrong_count) * eased),
      accuracy: Math.round((start.accuracy + (target.accuracy - start.accuracy) * eased) * 10) / 10
    }
    if (progress < 1) statsAnimationId = requestAnimationFrame(step)
  }
  statsAnimationId = requestAnimationFrame(step)
}

const loadStudyRecords = async () => {
  try {
    const res = await axios.get('/api/study/records')
    studyRecords.value = res.data.data || []
    selectedRecords.value = [] // 清空选择
  } catch (error) {
    console.error('加载学习记录失败:', error)
  }
}

// 学习记录选择处理
const handleSelectionChange = (selection) => {
  selectedRecords.value = selection
}

// 全选/取消全选
const toggleSelectAll = () => {
  if (selectedRecords.value.length === studyRecords.value.length) {
    selectedRecords.value = []
  } else {
    selectedRecords.value = [...studyRecords.value]
  }
}

// 确认删除单条学习记录
const confirmDeleteRecord = (row) => {
  ElMessageBox.confirm('确定要删除这条学习记录吗？', '删除确认', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    deleteStudyRecord(row.id)
  }).catch(() => {})
}

// 删除单条学习记录
const deleteStudyRecord = async (id) => {
  try {
    const res = await axios.delete(`/api/study/record/${id}`)
    if (res.data?.status === 'success') {
      ElMessage.success('删除成功')
      loadStudyRecords()
      loadStudyStats()
    } else {
      ElMessage.error(res.data?.message || '删除失败')
    }
  } catch (error) {
    console.error('删除失败:', error)
    ElMessage.error('删除失败')
  }
}

// 批量删除学习记录
const batchDeleteRecords = async () => {
  if (selectedRecords.value.length === 0) {
    ElMessage.warning('请先选择要删除的记录')
    return
  }
  ElMessageBox.confirm(`确定要删除选中的 ${selectedRecords.value.length} 条学习记录吗？`, '批量删除确认', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      const ids = selectedRecords.value.map(r => r.id)
      const res = await axios.post('/api/study/records/batch-delete', ids)
      if (res.data?.status === 'success') {
        ElMessage.success(res.data?.message || '批量删除成功')
        selectedRecords.value = []
        loadStudyRecords()
        loadStudyStats()
      } else {
        ElMessage.error('批量删除失败')
      }
    } catch (error) {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  }).catch(() => {})
}

// 清空所有学习记录
const clearAllRecords = () => {
  if (studyRecords.value.length === 0) {
    ElMessage.info('暂无学习记录')
    return
  }
  ElMessageBox.confirm('确定要清空所有学习记录吗？此操作不可恢复！', '清空确认', {
    confirmButtonText: '确定清空',
    cancelButtonText: '取消',
    type: 'warning',
    confirmButtonClass: 'el-button--danger'
  }).then(async () => {
    try {
      const res = await axios.delete('/api/study/records/all')
      if (res.data?.status === 'success') {
        ElMessage.success(res.data?.message || '已清空所有学习记录')
        selectedRecords.value = []
        loadStudyRecords()
        loadStudyStats()
      } else {
        ElMessage.error('清空失败')
      }
    } catch (error) {
      console.error('清空失败:', error)
      ElMessage.error('清空失败')
    }
  }).catch(() => {})
}

// 保存原始图谱数据
let originalNodes = []
let originalLinks = []
let allNodesData = []
let allLinksData = []
let currentZoomLevel = 1.0
let layoutCompleted = false
let collapsedNodes = new Set()

// ========== 保存当前筛选结果，防止缩放后数据丢失 ==========
let currentFilteredData = {
  nodes: [],
  links: []
}

// ========== 核心知识点列表（用于全局视图） ==========
const CORE_KNOWLEDGE_POINTS = [
  '导数计算', '不定积分', '定积分', '多元函数微分', '全微分', 
  '线性方程组', '特征值', '微分方程', '极限', '积分'
]

// ========== 章节分组节点 ==========
const CHAPTER_NODES = [
  { id: 'ch1', name: '函数、极限、连续', category: '章节', chapter: 'all' },
  { id: 'ch2', name: '一元函数微积分', category: '章节', chapter: 'all' },
  { id: 'ch3', name: '多元函数与微分方程', category: '章节', chapter: 'all' }
]

// ========== 根据缩放级别过滤节点和边 ==========
const filterByZoomLevel = (zoom, nodes, links) => {
  if (!nodes || nodes.length === 0) return { filteredNodes: [], filteredLinks: [] }
  
  let filteredNodes = []
  let filteredLinks = []
  
  if (zoom < 0.5) {
    // ========== 全局视图：仅显示章节节点 + 核心知识点 ==========
    const coreNodes = nodes.filter(n => CORE_KNOWLEDGE_POINTS.includes(n.name) && n.category !== '公式' && n.category !== '题型')
    filteredNodes = [...CHAPTER_NODES, ...coreNodes]
    
    // 只显示核心知识点之间的边
    const coreNames = new Set(coreNodes.map(n => n.name))
    filteredLinks = links.filter(l => {
      const src = String(l.source)
      const tgt = String(l.target)
      return coreNames.has(src) || coreNames.has(tgt)
    })
    
  } else if (zoom >= 0.5 && zoom <= 1.0) {
    // ========== 模块视图：显示所有核心知识点 + 重要关联边 ==========
    filteredNodes = nodes.filter(n => {
      // 显示知识点
      if (n.category === '知识点') return true
      // 显示真题（隐藏公式和题型）
      if (n.category === '真题') return true
      // 显示章节节点
      if (n.category === '章节') return true
      return false
    })
    
    // 只显示关联强度 >= 0.3 的边
    filteredLinks = links.filter(l => (l.strength || 0.5) >= 0.3)
    
  } else {
    // ========== 细节视图：显示全部节点和所有边 ==========
    filteredNodes = nodes
    filteredLinks = links.filter(l => (l.strength || 0.5) >= 0.3 || zoom > 1.2)
  }
  
  return { filteredNodes, filteredLinks }
}

// 渲染图谱
// @param {Object} data - 图谱数据 {nodes, links}
// @param {Boolean} isKnowledgeMode - 知识点开关是否开启（用于标签显示逻辑）
const renderGraph = (data, isKnowledgeMode = true) => {
  nextTick(() => {
    if (!graphChart.value) return
    
    if (chartInstance) {
      chartInstance.dispose()
    }
    chartInstance = echarts.init(graphChart.value)
    
    // ========== 节点样式配置 ==========
    // ========== 极简配色体系 ==========
    const categoryConfig = {
      '章节': { color: '#1D2129', symbol: 'rect', size: 35 },           // 深灰
      '知识点-核心': { color: '#165DFF', symbol: 'circle', size: 20 },  // 主色蓝
      '知识点-重要': { color: '#4080FF', symbol: 'circle', size: 15 }, // 浅主色
      '知识点-普通': { color: '#6AA1FF', symbol: 'circle', size: 10 }, // 更浅主色
      '真题': { color: '#FF7D00', symbol: 'roundRect', size: 18 },      // 橙色
      '公式': { color: '#F53F3F', symbol: 'diamond', size: 12 },        // 红色
      '题型': { color: '#00B42A', symbol: 'triangle', size: 14 }        // 绿色
    }
    
    // ========== 节点ID到颜色的映射 ==========
    const nodeColorMap = {}
    
    // ========== 处理节点 ==========
    const nodes = (data.nodes || []).map(node => {
      let config = categoryConfig['知识点-普通']
      let isCore = false
      
      if (node.category === '章节') {
        config = categoryConfig['章节']
      } else if (node.category === '知识点') {
        if (CORE_KNOWLEDGE_POINTS.includes(node.name)) {
          config = categoryConfig['知识点-核心']
          isCore = true
        } else if (node.importance === 'important' || (node.frequency || 0) >= 5) {
          config = categoryConfig['知识点-重要']
        } else {
          config = categoryConfig['知识点-普通']
        }
      } else if (node.category === '真题') {
        config = categoryConfig['真题']
      } else if (node.category === '公式') {
        config = categoryConfig['公式']
      } else if (node.category === '题型') {
        config = categoryConfig['题型']
      }
      
      const nodeId = String(node.id || node.name)
      nodeColorMap[nodeId] = config.color
      
      // ========== 标签显示逻辑 ==========
      // 核心规则：
      // 1. 知识点开关开启（混合模式）：知识点和章节显示标签，真题/公式/题型隐藏标签
      // 2. 知识点开关关闭（纯净模式）：所有可见节点都显示标签
      let shouldShowLabel
      if (isKnowledgeMode) {
        // 混合模式：只有知识点和章节显示标签
        shouldShowLabel = node.category === '知识点' || node.category === '章节'
      } else {
        // 纯净模式：所有节点都显示标签
        shouldShowLabel = true
      }
      
      // ========== 节点标签显示逻辑 ==========
      // 根据节点类型设置不同的字体大小和字重
      let labelFontSize, labelFontWeight
      if (isCore) {
        // 核心知识点：16px，加粗
        labelFontSize = 16
        labelFontWeight = 'bold'
      } else if (node.category === '真题') {
        // 真题：15px，medium
        labelFontSize = 15
        labelFontWeight = '500'
      } else if (node.category === '公式') {
        // 公式：15px，medium
        labelFontSize = 15
        labelFontWeight = '500'
      } else if (node.category === '题型') {
        // 题型：15px，medium
        labelFontSize = 15
        labelFontWeight = '500'
      } else if (node.category === '知识点') {
        // 普通知识点：14px，normal
        labelFontSize = 14
        labelFontWeight = 'normal'
      } else {
        // 章节等：14px
        labelFontSize = 14
        labelFontWeight = 'normal'
      }
      
      return {
        id: nodeId,
        name: node.name,
        category: node.category,
        importance: node.importance,
        difficulty: node.difficulty,
        frequency: node.frequency,
        isCore,
        symbol: config.symbol,
        symbolSize: config.size,
        label: {
          show: shouldShowLabel,
          fontSize: labelFontSize,
          fontWeight: labelFontWeight,
          fontFamily: 'Inter, system-ui, sans-serif',
          color: '#1D2129',
          lineHeight: 1.2,
          backgroundColor: 'rgba(255,255,255,0.95)',
          padding: [4, 8],  // 增加padding配合更大字体
          borderRadius: 4,
          offset: [0, 22]  // 增加间距，从18改为22（配合4px增量）
        },
        emphasis: {
          label: {
            show: true,
            fontSize: labelFontSize,
            fontWeight: 'bold',  // 悬停时文字加粗
            fontFamily: 'Inter, system-ui, sans-serif',
            lineHeight: 1.2,
            backgroundColor: 'rgba(255,255,255,0.98)',
            padding: [4, 8]
          },
          itemStyle: {
            shadowBlur: 16,
            shadowColor: config.color
          }
        },
        itemStyle: {
          color: config.color,
          borderColor: '#FFFFFF',
          borderWidth: 2
        },
        x: node.x,
        y: node.y,
        fixed: false
      }
    })
    
    // ========== 处理边（统一浅灰色） ==========
    const links = (data.links || []).map((link, index) => {
      const strength = link.strength || 0.5
      const width = Math.max(1, Math.min(3, strength * 4))
      
      return {
        source: String(link.source),
        target: String(link.target),
        strength: strength,
        lineStyle: {
          width: width,
          color: '#C9CDD4',
          opacity: 0.6,
          curveness: 0.08
        }
      }
    })
    
    // ========== 保存完整处理的节点数据（用于筛选） ==========
    // 保存完整的 ECharts 节点配置（包含 symbol、label 等配置），而不是原始数据
    originalNodes = nodes  // 保存完整处理的节点
    originalLinks = links
    allNodesData = nodes
    allLinksData = links
    
    // ========== 初始过滤（基于默认缩放级别） ==========
    const { filteredNodes, filteredLinks } = filterByZoomLevel(currentZoomLevel, nodes, links)
    
    // ========== ECharts 配置 ==========
    const option = {
      // 限制缩放范围
      aria: { enabled: false },
      tooltip: {
        trigger: 'item',
        triggerOn: 'mousemove',
        backgroundColor: 'rgba(255,255,255,0.98)',
        borderColor: '#E5E6EB',
        borderWidth: 1,
        borderRadius: 6,
        padding: [12, 16],
        textStyle: { color: '#1D2129', fontSize: 13 },
        formatter: (params) => {
          // 只处理节点数据
          if (params.dataType === 'node' && params.data) {
            const node = params.data
            let html = `<div style="font-weight:600;font-size:14px;margin-bottom:8px;color:#1D2129">${node.name || ''}</div>`
            html += `<div style="color:#4E5969;font-size:13px">类别: ${node.category || '知识点'}</div>`
            if (node.difficulty) html += `<div style="color:#4E5969;font-size:13px">难度: ${node.difficulty}</div>`
            if (node.frequency) html += `<div style="color:#4E5969;font-size:13px">考频: ${node.frequency}次</div>`
            if (node.isCore) html += `<div style="color:#165DFF;font-weight:600;font-size:13px;margin-top:4px">核心知识点</div>`
            return html
          }
          return null  // 其他情况不显示tooltip
        }
      },
      // 删除ECharts内置的重置按钮
      dataZoom: [],
      series: [{
        name: '知识图谱',
        type: 'graph',
        layout: 'force',
        data: filteredNodes,
        links: filteredLinks,
        roam: true,
        // 缩放限制
        scaleLimit: { min: 0.3, max: 2.0 },
        // 节点动画
        animation: true,
        animationDuration: 300,
        // 节点拖拽
        draggable: true,
        // 边的聚焦
        emphasis: {
          focus: 'adjacency',
          lineStyle: { width: 2.5, color: '#165DFF' },
          itemStyle: { shadowBlur: 12 }
        },
        // 力导向布局参数 - 优化节点集中在画布中央
        force: {
          repulsion: 2000,          // 节点斥力（微调，增大使节点更分散，避免拥挤）
          gravity: 0.15,             // 中心引力（增大，使节点更集中）
          edgeLength: [110, 160],    // 边的长度范围（微调，略微拉大间距）
          layoutAnimation: true,
          friction: 0.8,             // 摩擦力（增大，布局更稳定）
          alpha: 0.5,               // 初始alpha值
          alphaDecay: 0.03,          // alpha衰减（变慢，布局更充分）
          alphaIteration: 100        // 迭代次数（增加，布局更均匀）
        },
        // 连接线曲率
        autoCurveness: true,
        // 标签（系列级别配置，作为节点配置的默认值）
        label: {
          show: true,
          position: 'bottom',
          distance: 6,
          fontSize: 14,
          fontWeight: 'normal',
          fontFamily: 'Inter, system-ui, sans-serif',
          color: '#1D2129',
          lineHeight: 1.2
        }
      }]
    }
    
    chartInstance.setOption(option, true)
    layoutCompleted = false
    
    // ========== 监听缩放事件，强制保持筛选状态 ==========
    chartInstance.on('graphRoam', (params) => {
      const zoom = params.zoom || chartInstance.getModel().getComponent('grid')._roamZoom || 1
      currentZoomLevel = zoom
      
      // 缩放时强制用保存好的筛选数据刷新，防止ECharts偷偷恢复原始数据
      // 不重新计算筛选，只是确保保存的筛选数据被正确应用
      updateChart()
    })
    
    // ========== 监听布局完成事件，固定节点位置 ==========
    chartInstance.on('finished', () => {
      if (!layoutCompleted) {
        layoutCompleted = true
        // 可选：自动固定节点位置
        // const positions = chartInstance._model.option.series[0].data
        // positions.forEach(p => p.fixed = true)
      }
    })
    
    // ========== 点击节点高亮 ==========
    chartInstance.on('click', (params) => {
      if (params.dataType === 'node') {
        const clickedNode = params.data
        const nodeId = clickedNode.id
        
        // 获取直接邻居节点
        const neighbors = new Set()
        links.forEach(link => {
          if (String(link.source) === String(nodeId)) {
            neighbors.add(String(link.target))
          } else if (String(link.target) === String(nodeId)) {
            neighbors.add(String(link.source))
          }
        })
        
        // 更新节点和边的透明度
        const updatedNodes = nodes.map(node => {
          if (node.id === nodeId) {
            return {
              ...node,
              symbolSize: node.symbolSize * 1.3,
              itemStyle: { ...node.itemStyle, opacity: 1, shadowBlur: 20 }
            }
          } else if (neighbors.has(node.id)) {
            return {
              ...node,
              itemStyle: { ...node.itemStyle, opacity: 0.8 }
            }
          } else {
            return {
              ...node,
              itemStyle: { ...node.itemStyle, opacity: 0.2 }
            }
          }
        })
        
        const updatedLinks = links.map(link => {
          if (String(link.source) === String(nodeId) || String(link.target) === String(nodeId)) {
            return {
              ...link,
              lineStyle: { ...link.lineStyle, opacity: 1, width: (link.lineStyle.width || 1) * 1.5 }
            }
          } else {
            return {
              ...link,
              lineStyle: { ...link.lineStyle, opacity: 0.1 }
            }
          }
        })
        
        // 应用更新
        const { filteredNodes: currentNodes, filteredLinks: currentLinks } = filterByZoomLevel(currentZoomLevel, updatedNodes, updatedLinks)
        chartInstance.setOption({
          series: [{
            data: currentNodes,
            links: currentLinks
          }]
        })
        
        // 显示详情
        viewNodeDetail(params.data.name)
      }
    })
    
    // ========== 点击空白处恢复 ==========
    chartInstance.getZr().on('click', (event) => {
      if (!event.target) {
        const { filteredNodes: currentNodes, filteredLinks: currentLinks } = filterByZoomLevel(currentZoomLevel, nodes, links)
        chartInstance.setOption({
          series: [{
            data: currentNodes,
            links: currentLinks
          }]
        })
      }
    })
    
    // ========== 节点拖拽结束后固定位置 ==========
    chartInstance.on('dragEnd', (params) => {
      if (params.data) {
        params.data.fixed = true
        params.data.x = params.data.x
        params.data.y = params.data.y
      }
    })

    // ========== 监听缩放和拖拽结束事件 ==========
    chartInstance.on('graphroam', function () {
      // 缩放/拖拽结束后，延迟执行确保图表稳定
      nextTick(() => {
        setTimeout(() => {
          if (chartInstance && !chartInstance.isDisposed()) {
            chartInstance.resize()
          }
        }, 100)
      })
    })

    // ========== 滚轮事件处理：防止页面滚动与图谱缩放冲突 ==========
    const chartDom = graphChart.value
    if (chartDom) {
      chartDom.addEventListener('wheel', (e) => {
        e.stopPropagation()
      }, { passive: false })
    }
  })
}

// 筛选图谱 - 实时响应开关切换
const filterGraph = () => {
  // 1. 安全检查1：确保原始数据存在
  if (!originalNodes || !Array.isArray(originalNodes) || originalNodes.length === 0) {
    console.warn('原始数据为空，跳过筛选')
    return
  }

  // 安全检查2：确保图表实例有效
  if (!chartInstance || typeof chartInstance.setOption !== 'function') {
    console.warn('图表实例未初始化')
    return
  }

  // 安全检查3：确保图表未销毁
  try {
    if (chartInstance.isDisposed && chartInstance.isDisposed()) {
      console.warn('图表已销毁，跳过筛选')
      return
    }
  } catch (e) {
    console.warn('检查图表状态失败:', e)
    return
  }

  // 2. 从开关获取当前状态 - 确保是布尔值
  const showKnowledgePoint = !!showKnowledge.value
  const showExamPoint = !!showExam.value
  const showFormulaPoint = !!showFormula.value
  const showTypePoint = !!showType.value

  // 调试日志：打印所有开关状态
  console.log('开关状态：', { showKnowledge: showKnowledgePoint, showExam: showExamPoint, showFormula: showFormulaPoint, showType: showTypePoint })

  // 3. 筛选节点 - 每次都从 originalNodes 重新开始计算
  let filteredNodes = originalNodes
    .filter(node => {
      if (!node) return false
      const cat = node.category
      // 严格按类型+开关状态过滤
      if (cat === '知识点') return showKnowledgePoint
      if (cat === '真题') return showExamPoint
      if (cat === '公式') return showFormulaPoint
      if (cat === '题型') return showTypePoint
      // 章节节点也受开关控制，不再强制显示
      if (cat === '章节') return false
      // 其他未知类型，默认过滤
      return false
    })
    .map(node => ({ ...node })) // 创建新对象，避免修改原始数据

  // 3.1 安全兜底：如果所有开关关闭，强制清空节点
  if (!showKnowledgePoint && !showExamPoint && !showFormulaPoint && !showTypePoint) {
    console.log('所有开关关闭，清空图谱')
    filteredNodes = []
  }

  // 4. 筛选边 - 只保留两端节点都在 filteredNodes 里的边
  const nodeIds = new Set(filteredNodes.map(n => n.id))
  let filteredLinks = (originalLinks || []).filter(link => {
    if (!link) return false
    const sourceId = String(link.source)
    const targetId = String(link.target)
    return nodeIds.has(sourceId) && nodeIds.has(targetId)
  })

  // 4.1 按章节筛选（章节筛选优先级最高）
  // 获取节点章节：优先用 Neo4j 的 chapter 属性，回退到前端 chapterMap 关键词匹配
  const getNodeChapter = (node) => {
    if (node.chapter) return node.chapter
    // 回退：用节点名称关键词匹配 chapterMap
    for (const [keyword, ch] of Object.entries(chapterMap)) {
      if (node.name && node.name.includes(keyword)) return ch
    }
    return ''
  }
  if (selectedChapter.value && filteredNodes.length > 0) {
    filteredNodes = filteredNodes.filter(n => {
      if (n.category === '章节') return true
      return getNodeChapter(n) === selectedChapter.value
    })

    const chapterNodeIds = new Set(filteredNodes.map(n => n.id))
    filteredLinks = filteredLinks.filter(link => {
      const sourceId = String(link.source)
      const targetId = String(link.target)
      return chapterNodeIds.has(sourceId) && chapterNodeIds.has(targetId)
    })
  }

  // 5. 处理标签显隐逻辑 - 根据开关状态控制
  filteredNodes = filteredNodes.map(node => ({
    ...node,
    label: {
      ...node.label,
      show: (node.category === '知识点' && showKnowledgePoint) ||
            (node.category === '真题' && showExamPoint) ||
            (node.category === '公式' && showFormulaPoint) ||
            (node.category === '题型' && showTypePoint)
    }
  }))

  // 6. 保存当前筛选结果，防止缩放后数据丢失
  currentFilteredData.nodes = filteredNodes
  currentFilteredData.links = filteredLinks

  // 7. 安全更新视图
  try {
    updateChart()
  } catch (e) {
    console.error('更新图表失败:', e)
  }

  // 更新全局数据
  allNodesData = filteredNodes
  allLinksData = filteredLinks
}

// ========== 单独提取更新图表函数 ==========
const updateChart = () => {
  if (!chartInstance || !currentFilteredData.nodes) return
  
  // 检查图表实例是否有效
  try {
    if (chartInstance.isDisposed && chartInstance.isDisposed()) {
      console.warn('图表已销毁，跳过更新')
      return
    }
  } catch (e) {
    console.warn('检查图表状态失败:', e)
    return
  }
  
  chartInstance.setOption({
    series: [{
      data: currentFilteredData.nodes,
      links: currentFilteredData.links
    }]
  }, {
    notMerge: false,
    lazyUpdate: true
  })
}

// 查看节点详情
const viewNodeDetail = async (name) => {
  try {
    const res = await axios.get(`/api/knowledge/node/${encodeURIComponent(name)}`)
    if (res.data.data) {
      nodeDetail.value = { 
        ...res.data.data,
        related_questions: res.data.data.related_questions || []  // 直接使用后端返回的关联真题
      }
      showNodeDetail.value = true
    }
  } catch (error) {
    // 如果API不存在，使用本地数据
    const node = nodes.value.find(n => n.name === name)
    if (node) {
      nodeDetail.value = { 
        name: node.name, 
        category: node.category, 
        difficulty: node.difficulty,
        description: node.description,
        frequency: node.frequency,
        formula: node.formula,
        prerequisites: [],
        successors: [],
        related_exams: [],
        related_types: [],
        related_questions: []
      }
      showNodeDetail.value = true
    }
  }
}

// 查看章节详情
const viewChapter = async (chapter) => {
  selectedChapter.value = chapter
  const res = await axios.get('/api/knowledge/graph')
  const allNodes = res.data.nodes || []
  chapterKnowledgePoints.value = allNodes.filter(n => n.category === chapter.category)
  showChapterDetail.value = true
}

// 学习路径推荐
const recommendPath = async () => {
  if (!targetNode.value) {
    ElMessage.warning('请选择目标知识点')
    return
  }
  pathLoading.value = true
  try {
    const res = await axios.get(`/api/learning/path/${encodeURIComponent(targetNode.value)}`)
    const pathData = res.data.data?.path || []
    learningPath.value = pathData.map(name => ({ name, completed: false }))
    if (learningPath.value.length === 0) {
      learningPath.value = [{ name: targetNode.value, completed: false }]
    }
    ElMessage.success(`已生成 ${learningPath.value.length} 步学习路径`)
  } catch (error) {
    ElMessage.error('推荐失败')
  } finally {
    pathLoading.value = false
  }
}

// 切换节点完成状态
const toggleNodeComplete = (index) => {
  learningPath.value[index].completed = !learningPath.value[index].completed
}

// 计算属性：总错误次数
const totalErrors = computed(() => {
  return weakPoints.value.reduce((sum, w) => sum + w.error_count, 0)
})

// 计算属性：平均掌握度
const avgMastery = computed(() => {
  if (weakPoints.value.length === 0) return 0
  const sum = weakPoints.value.reduce((s, w) => s + w.mastery_level, 0)
  return Math.round(sum / weakPoints.value.length * 100)
})

// 检查知识点是否已在学习路径中
const isInPath = (name) => {
  return learningPath.value.some(p => p.name === name)
}

// 一键将所有薄弱点加入学习路径
const addAllWeakToPath = () => {
  let added = 0
  weakPoints.value.forEach(w => {
    if (!isInPath(w.knowledge_point)) {
      learningPath.value.push({ name: w.knowledge_point, completed: false })
      added++
    }
  })
  if (added > 0) {
    ElMessage.success(`已将 ${added} 个薄弱知识点加入学习路径`)
    activeTab.value = 'path'
  } else {
    ElMessage.info('所有薄弱点已在学习路径中')
  }
}

// 针对薄弱点进行练习
const practiceWeakPoints = () => {
  if (weakPoints.value.length === 0) {
    ElMessage.warning('暂无薄弱点')
    return
  }
  // 切换到练习模式，筛选薄弱点相关的题目
  activeTab.value = 'practice'
  // 可以传递薄弱点信息到练习模块
  ElMessage.info('已切换到练习模式，请选择相关知识点进行练习')
}

// 查看相关真题 - 跳转到真题练习页面
const viewRelatedExam = async (knowledgePoint) => {
  // 跳转到真题练习标签页
  activeTab.value = 'practice'
  selectedPracticeCategory.value = knowledgePoint
  
  // 确保练习题目已加载
  if (Object.keys(practiceQuestions.value).length === 0) {
    await loadPracticeQuestions()
  }
  
  // 检查该知识点是否有真题
  nextTick(() => {
    const questions = practiceQuestions.value[knowledgePoint]
    if (questions && questions.length > 0) {
      startPracticeCategory(knowledgePoint)
      ElMessage.success(`已加载 ${questions.length} 道相关真题`)
    } else {
      // 尝试模糊匹配
      const matchedKey = Object.keys(practiceQuestions.value).find(key => 
        key.includes(knowledgePoint) || knowledgePoint.includes(key)
      )
      if (matchedKey) {
        startPracticeCategory(matchedKey)
        ElMessage.success(`已加载 ${practiceQuestions.value[matchedKey].length} 道相关真题`)
      } else {
        ElMessage.info('暂无相关真题')
      }
    }
  })
}

// 添加到学习路径
const addToPath = (name) => {
  if (!learningPath.value.find(p => p.name === name)) {
    learningPath.value.push({ name, completed: false })
    ElMessage.success(`已将「${name}」添加到学习路径`)
  } else {
    ElMessage.info('该知识点已在学习路径中')
  }
}

// 从学习路径删除
const removeFromPath = (index) => {
  const removed = learningPath.value.splice(index, 1)[0]
  ElMessage.success(`已将「${removed.name}」从学习路径移除`)
}

// 加载错题
const loadWrongNotes = async () => {
  try {
    const res = await axios.get('/api/wrong-notes')
    wrongNotes.value = res.data.data || []
    if (wrongNotes.value.length > 0) {
      nextTick(() => renderWrongCharts())
    }
  } catch (error) {
    console.error('加载错题失败:', error)
  }
}

// 渲染错题统计图表
const renderWrongCharts = () => {
  if (wrongNotes.value.length === 0) return
  
  // 错误类型饼图
  const errorTypeCount = {}
  wrongNotes.value.forEach(w => {
    errorTypeCount[w.error_type] = (errorTypeCount[w.error_type] || 0) + 1
  })
  
  const typeChart = echarts.init(document.querySelector('.wrong-stats .el-col:nth-child(2) > div'))
  if (typeChart) {
    typeChart.setOption({
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: '60%',
        data: Object.entries(errorTypeCount).map(([name, value]) => ({ name, value })),
        label: { fontSize: 10 }
      }]
    })
  }
  
  // 知识点分布柱状图
  const knowledgeCount = {}
  wrongNotes.value.forEach(w => {
    knowledgeCount[w.knowledge_point] = (knowledgeCount[w.knowledge_point] || 0) + 1
  })
  
  const knowChart = echarts.init(document.querySelector('.wrong-stats .el-col:nth-child(3) > div'))
  if (knowChart) {
    const topKnowledge = Object.entries(knowledgeCount).sort((a, b) => b[1] - a[1]).slice(0, 5)
    knowChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: topKnowledge.map(k => k[0]) },
      yAxis: { type: 'value' },
      series: [{
        type: 'bar',
        data: topKnowledge.map(k => k[1]),
        itemStyle: { color: '#F56C6C' }
      }]
    })
  }
}

// 添加错题
const addWrongNote = async () => {
  if (!newWrongNote.value.question || !newWrongNote.value.knowledge_point) {
    ElMessage.warning('请填写完整信息')
    return
  }
  try {
    await axios.post('/api/wrong-notes', newWrongNote.value)
    ElMessage.success('添加成功')
    showAddWrong.value = false
    newWrongNote.value = { question: '', knowledge_point: '', error_type: '', correct_answer: '', explanation: '' }
    loadWrongNotes()
    loadDiagnosis()
  } catch (error) {
    ElMessage.error('添加失败')
  }
}

// 确认删除错题（带二次确认弹窗）
const confirmDeleteWrongNote = (row) => {
  ElMessageBox.confirm('确定要删除这道错题吗？', '删除确认', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning',
    confirmButtonClass: 'el-button--danger'
  }).then(() => {
    deleteWrongNote(row.id)
  }).catch(() => {
    // 用户取消删除
  })
}

// 删除错题
const deleteWrongNote = async (id) => {
  try {
    const res = await axios.delete(`/api/wrong-notes/${id}`)
    if (res.data?.status === 'success') {
      ElMessage.success('删除成功')
      loadWrongNotes()
    } else {
      ElMessage.error('删除失败')
    }
  } catch (error) {
    console.error('删除错题失败:', error)
    ElMessage.error('删除失败')
  }
}

// 查看错题详情
const viewWrongDetail = (row) => {
  wrongDetail.value = row
  showWrongDetail.value = true
}

// 薄弱点诊断
const loadDiagnosis = async () => {
  try {
    const res = await axios.get('/api/diagnosis/weak-points')
    weakPoints.value = res.data.data?.weak_points || []
    if (weakPoints.value.length > 0) {
      nextTick(() => renderDiagnosisCharts())
    }
  } catch (error) {
    ElMessage.error('诊断失败')
  }
}

// 渲染诊断图表
const renderDiagnosisCharts = () => {
  if (weakPoints.value.length === 0) return

  const weakData = weakPoints.value
  const displayCount = Math.min(weakData.length, 6)

  // 雷达图
  const radarEl = radarChart.value
  if (radarEl) {
    const instance = echarts.init(radarEl)
    const categories = weakData.slice(0, displayCount).map(w => w.knowledge_point)
    const mastery = weakData.slice(0, displayCount).map(w => Math.round(w.mastery_level * 100))
    instance.setOption({
      tooltip: {
        formatter: (params) => {
          const data = params[0]
          if (!data || !data.value) return ''
          return data.value.map((v, i) => `${categories[i]}: ${v}%`).join('<br>')
        }
      },
      radar: {
        radius: '65%',
        indicator: categories.map(c => ({ name: c, max: 100 })),
        axisName: {
          color: '#1D2129',
          fontSize: 12
        },
        splitArea: {
          areaStyle: { color: ['rgba(22, 93, 255, 0.02)', 'rgba(22, 93, 255, 0.04)'] }
        },
        splitLine: {
          lineStyle: { color: 'rgba(0,0,0,0.08)' }
        },
        axisLine: {
          lineStyle: { color: 'rgba(0,0,0,0.08)' }
        }
      },
      series: [{
        type: 'radar',
        data: [{
          value: mastery,
          name: '掌握度',
          areaStyle: { color: 'rgba(22, 93, 255, 0.25)' },
          lineStyle: { color: '#165DFF', width: 2 },
          itemStyle: { color: '#165DFF' }
        }]
      }]
    })
    instance.resize()
  }

  // 柱状图 - 限制显示前8个，避免标签重叠
  const barEl = weakBarChart.value
  if (barEl) {
    const instance = echarts.init(barEl)
    // 只取前8个薄弱点，避免标签过于密集
    const displayBarData = weakData.slice(0, 8)
    const barNames = displayBarData.map(w => w.knowledge_point)
    const barValues = displayBarData.map(w => w.error_count)
    instance.setOption({
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params) => {
          const p = params[0]
          return `${p.name}<br/>错误次数: ${p.value}`
        }
      },
      grid: {
        left: 10,
        right: 20,
        top: 25,
        bottom: 70,
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: barNames,
        axisLabel: {
          rotate: 40,
          fontSize: 10,
          color: '#4E5969',
          interval: 0,
          overflow: 'break',
          width: 60,
          lineHeight: 14
        },
        axisLine: { lineStyle: { color: '#E5E6EB' } },
        axisTick: { alignWithLabel: true }
      },
      yAxis: {
        type: 'value',
        name: '次数',
        nameTextStyle: { color: '#86909C', fontSize: 11, padding: [0, 0, 0, -20] },
        axisLabel: { color: '#86909C', fontSize: 11 },
        splitLine: { lineStyle: { color: '#F2F3F5', type: 'dashed' } }
      },
      series: [{
        type: 'bar',
        data: barValues.map(v => ({
          value: v,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#F76560' },
              { offset: 1, color: '#F53F3F' }
            ]),
            borderRadius: [4, 4, 0, 0]
          }
        })),
        barMaxWidth: 28,
        barMinWidth: 12,
        barGap: '20%',
        label: {
          show: true,
          position: 'top',
          color: '#F53F3F',
          fontSize: 10,
          fontWeight: 'bold'
        }
      }]
    })
    instance.resize()
  }
}

// 智能推荐
// 获取真实真题
// 渲染LaTeX公式 - 使用KaTeX直接渲染
import katex from 'katex'

const renderLatex = (text) => {
  if (!text) return ''

  // 先处理换行符，转为<br>标签
  text = text.replace(/\n/g, '<br>')

  try {
    // 处理 $$...$$ 显示公式
    text = text.replace(/\$\$([\s\S]*?)\$\$/g, (match, formula) => {
      return katex.renderToString(formula, { displayMode: true, throwOnError: false, output: 'html' })
    })
    // 处理 $...$ 行内公式
    text = text.replace(/\$([^$\n]+?)\$/g, (match, formula) => {
      return katex.renderToString(formula, { displayMode: false, throwOnError: false, output: 'html' })
    })
  } catch (e) {
    console.warn('LaTeX渲染错误:', e)
  }
  return text
}

// 检查KaTeX加载状态（现在已通过npm安装，无需动态加载）
const checkKaTeX = () => {
  console.log('KaTeX已通过npm包引入')
}

// 在元素中渲染LaTeX（兼容模式）
const renderLatexInEl = (el) => {
  if (!el) return
  try {
    if (window.katex) {
      // 查找元素中的文本节点并渲染
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false)
      let node
      const nodesToReplace = []
      while (node = walker.nextNode()) {
        if (node.textContent.includes('$')) {
          nodesToReplace.push(node)
        }
      }
      nodesToReplace.forEach(textNode => {
        const parent = textNode.parentNode
        const span = document.createElement('span')
        span.innerHTML = renderLatex(textNode.textContent)
        parent.replaceChild(span, textNode)
      })
    }
  } catch (e) {
    console.warn('LaTeX元素渲染错误:', e)
  }
}

// 切换答案显示
const toggleAnswer = (q) => {
  q.showAnswer = !q.showAnswer
}

// 切换练习题答案显示
const toggleExerciseAnswer = (ex) => {
  ex.showAnswer = !ex.showAnswer
}

const getExamQuestions = async () => {
  try {
    const res = await axios.get('/api/knowledge/exams')
    const exams = res.data.data || []
    // 适配字段名
    return exams.map(q => ({
      ...q,
      type: q.type || q.question_type || '解答题'
    }))
  } catch (error) {
    console.error('获取真题失败:', error)
    return []
  }
}

const getRecommendations = async () => {
  recommendLoading.value = true
  try {
    // 获取所有真题
    const allExams = await getExamQuestions()
    
    // 模拟GNN推荐结果（实际项目中应调用 /api/gnn/recommend）
    const knowledgePoints = ['极限计算', '导数应用', '微分方程', '二重积分', '线性代数']
    const selectedPoints = knowledgePoints.slice(0, 3).map((kp, idx) => {
      // 匹配对应的真题分类
      let category = kp + '真题'
      let exams = allExams.filter(e => e.category === category).slice(0, 2)
      
      // 如果没有匹配到，使用通用题目
      if (exams.length === 0) {
        exams = [
          {
            content: `【${kp}】设函数f(x)，求${kp}相关问题...`,
            answer: '（详见解析）',
            analysis: '根据基本定义和方法求解',
            year: 2024,
            type: '解答题'
          }
        ]
      }
      
      return {
        knowledge_point: kp,
        priority: idx === 0 ? '高' : idx === 1 ? '中' : '一般',
        mastery: 0.3 + Math.random() * 0.5,
        frequency: Math.floor(Math.random() * 8 + 3),
        exams: exams
      }
    })
    
    recommendations.value = selectedPoints.map(rec => ({
      ...rec,
      reason: `您在${rec.knowledge_point}知识点的掌握度仅为${Math.round(rec.mastery*100)}%，该知识点近10年考了${rec.frequency}次，是数二高频考点。建议从历年真题开始练习。`,
      exercises: rec.exams.map((ex, i) => ({
        title: `【${ex.year}年真题】${ex.type}`,
        content: ex.content,
        answer: ex.answer,
        analysis: ex.analysis,
        showAnswer: false
      }))
    }))
    
    ElMessage.success(`已生成 ${recommendations.value.length} 条推荐`)
  } catch (error) {
    ElMessage.error('推荐失败')
  } finally {
    recommendLoading.value = false
  }
}

// 知识点查询
const queryKnowledge = async () => {
  if (!queryNode.value) {
    ElMessage.warning('请选择知识点')
    return
  }
  queryLoading.value = true
  try {
    const res = await axios.get(`/api/knowledge/node/${encodeURIComponent(queryNode.value)}`)
    if (res.data.data) {
      queryResult.value = res.data.data
    }
  } catch (error) {
    // 使用本地数据
    const node = nodes.value.find(n => n.name === queryNode.value)
    if (node) {
      queryResult.value = node
    }
  } finally {
    queryLoading.value = false
  }
}

// 辅助函数
const getCategoryType = (cat) => {
  const types = { '知识点': '', '真题': 'warning', '公式': 'success', '题型': 'info' }
  return types[cat] || ''
}

const getCategoryColor = (cat) => {
  const colors = { '知识点': '#409EFF', '真题': '#F56C6C', '公式': '#E6A23C', '题型': '#67C23A' }
  return colors[cat] || '#409EFF'
}

const getCategoryTagType = (cat) => {
  const types = { '知识点': 'primary', '真题': 'warning', '公式': 'success', '题型': 'info' }
  return types[cat] || 'primary'
}

const getDifficultyType = (diff) => {
  const types = { 1: 'success', 2: '', 3: 'warning', 4: 'danger' }
  return types[diff] || ''
}

const getMasteryColor = (level) => {
  if (level < 0.5) return '#F56C6C'
  if (level < 0.8) return '#E6A23C'
  return '#67C23A'
}

const getErrorTypeTag = (type) => {
  const types = { '计算错误': 'danger', '概念理解错误': 'warning', '审题错误': 'info', '方法选择错误': '', '粗心大意': 'success' }
  return types[type] || ''
}

const getPriorityType = (priority) => {
  if (priority === '高') return 'danger'
  if (priority === '中') return 'warning'
  return 'info'
}

const getDefaultSuggestion = (mastery) => {
  if (mastery < 0.3) return '建议先复习基础概念，再进行专项练习'
  if (mastery < 0.5) return '建议观看相关视频教程，加强理解'
  return '建议通过刷题巩固，提高熟练度'
}

onMounted(() => {
  checkKaTeX() // 确保KaTeX加载
  loadGraphData()
  loadChapters()
  loadWrongNotes()
  loadDiagnosis()
  loadPracticeQuestions()
  loadDailyPractice()
  loadStudyStats()
  loadStudyRecords()

  // 顶部卡片定时器
  startCounterAnimation()
  updateCountdown()
  updateClock()
  setInterval(updateCountdown, 1000)
  setInterval(updateClock, 1000)
})
</script>

<style>
/* ========== 全局基础样式 ========== */
* { margin: 0; padding: 0; box-sizing: border-box; }
body { 
  font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; 
  background: #F5F7FA; 
  color: #1D2129;
  line-height: 1.6;
}
.container { min-height: 100vh; padding: 0 24px; }

/* ========== 顶部导航栏 ========== */
.el-header { 
  background: #FFFFFF; 
  border-bottom: 1px solid #E5E6EB;
  padding: 16px 24px;
  display: flex;
  flex-direction: row;
  align-items: center;
  height: auto;
  min-height: 64px;
  box-sizing: border-box;
}
.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}
.header-user {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}
.el-header h1 { 
  margin-bottom: 0; 
  font-size: 20px; 
  font-weight: 700;
  color: #165DFF;
  line-height: 1.3;
}
.el-header p { 
  font-size: 12px; 
  color: #86909C;
  line-height: 1.3;
  margin-top: 2px;
}

/* ========== 顶部数据卡片 - 全宽单行紧凑版 ========== */
.top-cards {
  display: flex;
  gap: 16px;
  width: 100%;
  max-width: 100%;
  margin: 16px auto;
  padding: 0 24px;
  flex-wrap: nowrap;
  box-sizing: border-box;
}
.top-card {
  flex: 1;
  min-width: 0;
  height: 88px;
  padding: 0 16px;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04), 0 1px 4px rgba(0, 0, 0, 0.02);
  display: flex;
  align-items: center;
  gap: 10px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: default;
}
.top-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08), 0 2px 8px rgba(0, 0, 0, 0.04);
}
.top-card-icon {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: transform 0.3s ease;
}
.top-card:hover .top-card-icon {
  transform: scale(1.05);
}
.top-card-icon .el-icon {
  font-size: 22px !important;
}
.icon-blue {
  background: linear-gradient(135deg, rgba(64, 158, 255, 0.12), rgba(64, 158, 255, 0.06));
  color: #409EFF;
}
.icon-orange {
  background: linear-gradient(135deg, rgba(250, 140, 22, 0.12), rgba(250, 140, 22, 0.06));
  color: #FA8C16;
}
.icon-green {
  background: linear-gradient(135deg, rgba(0, 180, 42, 0.12), rgba(0, 180, 42, 0.06));
  color: #00B42A;
}
.top-card-body {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
  flex: 1;
  overflow: visible;
}
.top-card-label {
  font-size: 12px;
  color: #86909C;
  line-height: 1.3;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: visible;
}
.top-card-value {
  font-weight: 700;
  line-height: 1.2;
  white-space: nowrap;
  overflow: visible;
  display: block;
}
.value-blue { color: #409EFF; font-size: 22px; letter-spacing: 0.5px; }
.value-orange { color: #FA8C16; font-size: 18px; letter-spacing: 0.5px; }
.value-green { color: #00B42A; font-size: 16px; letter-spacing: 0.5px; }

/* 窄屏幕再次缩小 */
@media screen and (max-width: 900px) {
  .top-cards { gap: 12px; padding: 0 16px; }
  .top-card { height: 72px; padding: 0 12px; gap: 8px; border-radius: 12px; }
  .top-card-icon { width: 34px; height: 34px; border-radius: 10px; }
  .top-card-icon .el-icon { font-size: 18px !important; }
  .top-card-label { font-size: 11px; }
  .value-blue { font-size: 18px; }
  .value-orange { font-size: 15px; }
  .value-green { font-size: 13px; }
}
@media screen and (max-width: 500px) {
  .top-cards { gap: 8px; padding: 0 12px; margin: 10px auto; }
  .top-card { height: 60px; padding: 0 8px; gap: 6px; border-radius: 10px; }
  .top-card-icon { width: 28px; height: 28px; border-radius: 8px; }
  .top-card-icon .el-icon { font-size: 14px !important; }
  .top-card-label { font-size: 10px; margin-bottom: 2px; }
  .value-blue { font-size: 15px; }
  .value-orange { font-size: 12px; }
  .value-green { font-size: 11px; }
}

/* 导航标签样式 */
.main-tabs { padding: 24px; }

/* ========== 导航栏 Tab 选中样式 ========== */
.el-tabs__nav {
  gap: 32px;
}
.el-tabs__item.is-active {
  color: #165DFF !important;
  font-weight: 600;
  position: relative;
}
.el-tabs__item.is-active::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 40px;
  height: 2px;
  background: #165DFF;
  border-radius: 2px;
}
.el-tabs__active-bar {
  display: none;
}
.el-tabs__nav-wrap::after {
  background-color: #E5E6EB !important;
}

/* ========== 知识图谱卡片 ========== */
.graph-card { 
  margin-bottom: 24px; 
  background: #FFFFFF;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.graph-card .el-card__header {
  border-bottom: 1px solid #E5E6EB;
  padding: 16px 24px;
}
.card-header { 
  display: flex; 
  justify-content: space-between; 
  align-items: center; 
  flex-wrap: wrap; 
  gap: 16px; 
}
.card-header > span {
  font-size: 16px;
  font-weight: 600;
  color: #1D2129;
}
.header-controls { 
  display: flex; 
  align-items: center; 
  flex-wrap: wrap; 
  gap: 12px; 
}
.filter-switches { 
  display: flex; 
  gap: 16px; 
}
.filter-switches .el-switch { 
  margin-right: 0; 
}

/* ========== 统计卡片区域 ========== */
.graph-stats { 
  margin-bottom: 24px; 
  padding: 24px;
  background: #FFFFFF;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.stat-card { 
  padding: 24px; 
  border-radius: 12px; 
  text-align: center; 
  background: #E8F3FF;
  border: 1px solid #C9CDD4;
}
.stat-value { 
  font-size: 28px; 
  font-weight: 700; 
  color: #165DFF;
  line-height: 1.4;
}
.stat-label { 
  font-size: 14px; 
  color: #4E5969; 
  margin-top: 8px;
}

/* ========== 图谱容器 ========== */
.graph-container { 
  width: 100%; 
  height: 500px; 
  border-radius: 12px; 
  background: #FFFFFF;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}

/* ========== 按钮样式 ========== */
.el-button {
  height: 36px !important;
  border-radius: 6px !important;
  font-weight: 500;
  padding: 0 20px;
}
.el-button--primary {
  background-color: #165DFF !important;
  border-color: #165DFF !important;
  border-radius: 6px !important;
  font-weight: 500;
}
.el-button--primary:hover {
  background-color: #0E42D2 !important;
  border-color: #0E42D2 !important;
}
.el-button--warning {
  background-color: #FFFFFF !important;
  border-color: #165DFF !important;
  color: #165DFF !important;
  border-radius: 6px !important;
}
.el-button--warning:hover {
  background-color: #E8F3FF !important;
}
.el-button--success {
  background-color: #165DFF !important;
  border-color: #165DFF !important;
  color: #FFFFFF !important;
}
.el-button--success:hover {
  background-color: #0E42D2 !important;
  border-color: #0E42D2 !important;
}
.el-button--danger {
  background-color: #F53F3F !important;
  border-color: #F53F3F !important;
}
.el-button--info {
  background-color: #4E5969 !important;
  border-color: #4E5969 !important;
}

/* ========== 次要按钮样式（浅蓝背景） ========== */
.btn-secondary {
  background-color: #E8F3FF !important;
  border: 1px solid #B3D4FF !important;
  border-radius: 6px !important;
  color: #165DFF !important;
  height: 36px !important;
  font-weight: 500 !important;
  transition: background-color 0.2s ease !important;
}
.btn-secondary:hover {
  background-color: #D0E3FF !important;
  border-color: #B3D4FF !important;
  color: #165DFF !important;
}
.btn-secondary:focus {
  background-color: #E8F3FF !important;
  border-color: #B3D4FF !important;
  color: #165DFF !important;
}

/* ========== 开关样式 ========== */
.el-switch.is-checked .el-switch__core {
  background-color: #165DFF !important;
  border-color: #165DFF !important;
}

/* ========== 下拉框样式 ========== */
.el-select .el-input__wrapper {
  border-radius: 6px !important;
}
.el-input__wrapper {
  border-radius: 6px !important;
}

/* ========== 章节卡片 ========== */
.chapter-card { 
  margin-bottom: 16px;
  border-radius: 12px;
  border: 1px solid #E5E6EB;
}
.chapter-header { 
  display: flex; 
  justify-content: space-between; 
  align-items: center; 
}

/* ========== 学习路径 ========== */
.path-intro { margin-bottom: 16px; }
.path-display { 
  margin-top: 20px; 
  padding: 20px; 
  background: #F5F7FA; 
  border-radius: 12px; 
}
.path-header { margin-bottom: 16px; }
.path-steps { 
  font-size: 13px; 
  color: #4E5969; 
  margin-top: 8px; 
}
.path-node { 
  display: flex; 
  align-items: center; 
  gap: 12px; 
}
.completed-node { 
  text-decoration: line-through; 
  color: #165DFF; 
}

/* ========== 统计卡片 ========== */
.stat-card {
  background: #FFFFFF;
  border: 1px solid #E8F3FF;
  border-radius: 12px;
  padding: 24px;
  text-align: center;
}
.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #165DFF;
}
.stat-label {
  font-size: 14px;
  color: #86909C;
  margin-top: 8px;
}
.weak-point {
  font-weight: bold;
  color: #165DFF;
}
.suggestion-text {
  font-size: 13px;
  color: #606266;
}

/* ========== 错题统计 ========== */
.wrong-stats { 
  margin-bottom: 24px; 
  padding: 24px; 
  background: #FFFFFF; 
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.mini-stat { text-align: center; padding: 16px; }
.mini-value { 
  font-size: 24px; 
  font-weight: 700; 
  color: #165DFF; 
}
.mini-label { font-size: 14px; color: #86909C; }

/* ========== 图表卡片 ========== */
.chart-card { 
  background: #FFFFFF; 
  padding: 24px; 
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  height: 380px;
}
.chart-card h4 { 
  margin-bottom: 16px; 
  color: #1D2129;
  font-weight: 600;
}

/* ========== 推荐卡片 ========== */
.recommend-card { 
  margin-bottom: 16px;
  border-radius: 12px;
  border: 1px solid #E5E6EB;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.recommend-header { 
  display: flex; 
  align-items: center;
}
.rec-title { 
  font-weight: 600; 
  font-size: 16px;
  color: #1D2129;
}
.recommend-reason { 
  margin-bottom: 16px;
  padding: 16px;
  background: #E8F3FF;
  border-radius: 8px;
}
.recommend-reason .el-alert {
  background: transparent !important;
  border: none !important;
}
.recommend-reason .el-alert__title {
  color: #165DFF !important;
  font-weight: 600;
}
.recommend-exercises { 
  padding: 0 24px 24px;
}
.recommend-exercises h4 { 
  margin: 16px 0; 
  color: #165DFF;
  font-weight: 600;
}
.exercise-item { 
  padding: 20px; 
  background: #F5F7FA; 
  border-radius: 8px; 
  margin-bottom: 12px; 
}
.exercise-title { 
  font-weight: 600; 
  margin-bottom: 12px;
  color: #1D2129;
}
.exercise-content { 
  font-size: 14px; 
  color: #4E5969; 
  margin-bottom: 12px; 
}
.exercise-answer { margin: 12px 0; }
.exercise-detail { 
  padding: 16px; 
  background: #FFFFFF; 
  border-radius: 6px; 
  margin-top: 12px; 
  font-size: 14px;
  color: #4E5969;
}

/* ========== 查询结果 ========== */
.query-result { margin-top: 24px; }
.formula-text { 
  background: #F5F7FA; 
  padding: 12px 16px; 
  border-radius: 6px; 
  font-family: 'SF Mono', Monaco, 'Courier New', monospace;
  color: #1D2129;
}
.formula-display { 
  background: #F5F7FA; 
  padding: 16px 20px; 
  border-radius: 6px; 
  display: block; 
  font-family: 'SF Mono', Monaco, 'Courier New', monospace;
  color: #1D2129;
}
.query-actions { 
  display: flex; 
  gap: 12px; 
  margin-top: 24px;
}

/* ========== 智能问答样式 ========== */
.chat-container { 
  display: flex; 
  flex-direction: column; 
  height: 500px; 
}
.chat-messages { 
  flex: 1; 
  overflow-y: auto; 
  padding: 20px; 
  background: #F5F7FA; 
  border-radius: 12px; 
}
.chat-message { 
  display: flex; 
  margin-bottom: 20px; 
  align-items: flex-start; 
}
.chat-message.user { 
  flex-direction: row-reverse; 
}
.chat-message .message-avatar {
  width: 36px; 
  height: 36px; 
  border-radius: 50%;
  background: #165DFF; 
  color: white; 
  display: flex;
  align-items: center; 
  justify-content: center; 
  font-size: 12px;
  font-weight: 600;
  margin: 0 12px; 
  flex-shrink: 0;
}
.chat-message.assistant .message-avatar { 
  background: #4E5969; 
}
.chat-message .message-content {
  max-width: 70%; 
  padding: 14px 18px; 
  border-radius: 12px;
  background: #FFFFFF; 
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
  line-height: 1.6;
  color: #1D2129;
  text-align: left;
}
.chat-message.assistant .message-content { 
  background: #FFFFFF; 
  color: #1D2129; 
}
.chat-message.user .message-content { 
  background: #165DFF; 
  color: #FFFFFF; 
}
.chat-input { 
  margin-top: 16px; 
}
.chat-input .el-textarea__inner {
  height: 44px !important;
  min-height: 44px !important;
  border-radius: 8px !important;
}

/* ========== 真题练习样式 ========== */
.practice-category-card { 
  margin-bottom: 16px; 
  text-align: center;
  border-radius: 12px;
  border: 1px solid #E5E6EB;
}
.practice-category-card .category-info p { 
  margin: 12px 0; 
  color: #4E5969; 
}
.practice-session { padding: 24px 0; }
.practice-session .el-progress { margin-bottom: 24px; }
.practice-question { 
  background: #FFFFFF; 
  padding: 24px; 
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.practice-question .question-header { margin-bottom: 16px; display: flex; gap: 8px; align-items: center; }
.practice-question .question-content { 
  font-size: 16px; 
  font-weight: 600;
  margin: 16px 0; 
  line-height: 1.8;
  color: #1D2129;
  text-align: center;
}
.practice-question .question-actions { 
  margin-top: 16px; 
  display: flex; 
  gap: 12px; 
}
/* 查看答案按钮样式 */
.view-answer-btn {
  background: #E8F3FF !important;
  border-color: #E8F3FF !important;
  color: #165DFF !important;
}
/* 答案输入框样式 */
.practice-answer-input .el-textarea__inner {
  min-height: 44px !important;
  height: 44px !important;
  padding: 12px 16px !important;
  border-radius: 8px !important;
  font-size: 14px !important;
  resize: none !important;
}
/* 答案反馈样式 */
.answer-feedback {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  border-radius: 12px;
  margin: 16px 0;
  font-weight: 600;
  font-size: 16px;
}
.answer-feedback.correct {
  background: #E8F8F0;
  border: 1px solid #00AE64;
}
.answer-feedback.wrong {
  background: #FFF1E8;
  border: 1px solid #FF4D4F;
}
.answer-feedback .feedback-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
}
.answer-feedback.correct .feedback-icon {
  background: #00AE64;
  color: white;
}
.answer-feedback.wrong .feedback-icon {
  background: #FF4D4F;
  color: white;
}
.answer-feedback.correct .icon-correct {
  color: white;
}
.answer-feedback.wrong .icon-wrong {
  color: white;
}
.answer-feedback .feedback-text {
  color: inherit;
}
/* 答案提示样式 */
.answer-hint {
  margin-top: 16px;
  padding: 16px;
  background: #FFF9E6;
  border-radius: 8px;
  border: 1px solid #FFD700;
  color: #4E5969;
}
/* 答案显示区域 */
.answer-reveal { 
  margin-top: 16px; 
  padding: 20px; 
  background: #F5F7FA; 
  border-radius: 12px;
  color: #4E5969;
}
/* 练习结果页面 */
.practice-result {
  padding: 32px;
  text-align: center;
}
.practice-result .result-header h2 {
  font-size: 28px;
  font-weight: 700;
  color: #1D2129;
  margin-bottom: 32px;
}
.practice-result .result-stats {
  display: flex;
  justify-content: center;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 32px;
}
.practice-result .stat-card {
  background: #FFFFFF;
  border: 1px solid #E8F3FF;
  border-radius: 12px;
  padding: 20px 24px;
  min-width: 120px;
  text-align: center;
}
.practice-result .stat-card .stat-value {
  font-size: 32px;
  font-weight: 700;
  color: #165DFF;
  margin-bottom: 8px;
}
.practice-result .stat-card .stat-label {
  font-size: 14px;
  color: #86909C;
}
.practice-result .stat-card.correct {
  background: #E8F8F0;
  border-color: #00AE64;
}
.practice-result .stat-card.correct .stat-value {
  color: #00AE64;
}
.practice-result .stat-card.wrong {
  background: #FFF1E8;
  border-color: #FF4D4F;
}
.practice-result .stat-card.wrong .stat-value {
  color: #FF4D4F;
}
.practice-result .stat-card.time {
  background: #F5F7FA;
  border-color: #E5E6EB;
}
.practice-result .stat-card.time .stat-value {
  color: #4E5969;
}
.practice-result .result-actions {
  display: flex;
  justify-content: center;
  gap: 16px;
}

/* ========== 考前模拟样式 ========== */
.exam-info { text-align: center; padding: 40px; }
.exam-info h3 { 
  margin-bottom: 16px; 
  color: #1D2129;
  font-weight: 600;
}
.exam-info p { 
  color: #4E5969; 
  margin-bottom: 24px; 
}
.exam-session { padding: 24px 0; }
.exam-header { 
  display: flex; 
  gap: 16px; 
  align-items: center; 
  margin-bottom: 24px; 
}
.exam-question { 
  background: #FFFFFF; 
  padding: 24px; 
  margin-bottom: 16px; 
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.exam-question .question-header { margin-bottom: 12px; }
.exam-question .question-number { 
  font-size: 18px; 
  font-weight: 700; 
  margin-right: 12px;
  color: #165DFF;
}
.exam-question .question-content { 
  margin: 12px 0 16px; 
  font-size: 15px; 
  line-height: 1.8;
  color: #1D2129;
}

/* ========== 考试结果样式 ========== */
.exam-result { padding: 24px 0; }
.exam-result .result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: 600;
}
.exam-result .score-display {
  display: flex;
  justify-content: center;
  padding: 32px 0;
}
.exam-result .score-circle {
  width: 160px;
  height: 160px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 6px solid;
}
.exam-result .score-circle.level-success {
  border-color: #67C23A;
  background: linear-gradient(135deg, #f0f9eb 0%, #e1f3d8 100%);
}
.exam-result .score-circle.level-primary {
  border-color: #409EFF;
  background: linear-gradient(135deg, #ecf5ff 0%, #d9ecff 100%);
}
.exam-result .score-circle.level-warning {
  border-color: #E6A23C;
  background: linear-gradient(135deg, #fdf6ec 0%, #faecd8 100%);
}
.exam-result .score-circle.level-danger {
  border-color: #F56C6C;
  background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%);
}
.exam-result .score-number {
  font-size: 56px;
  font-weight: 700;
  line-height: 1;
}
.exam-result .score-label {
  font-size: 18px;
  color: #606266;
}
.exam-result .result-stats {
  margin-bottom: 32px;
}
.exam-result .stat-item {
  text-align: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 12px;
}
.exam-result .stat-item.correct {
  background: linear-gradient(135deg, #f0f9eb 0%, #e1f3d8 100%);
}
.exam-result .stat-item.wrong {
  background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%);
}
.exam-result .stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}
.exam-result .stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}
.exam-result .wrong-questions-section {
  margin-top: 24px;
}
.exam-result .wrong-question-item {
  background: #fff5f5;
  padding: 20px;
  margin-bottom: 16px;
  border-radius: 12px;
  border-left: 4px solid #F56C6C;
}
.exam-result .wrong-question-item .question-header {
  margin-bottom: 12px;
}
.exam-result .answer-comparison {
  margin-top: 16px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
}
.exam-result .answer-comparison .user-answer,
.exam-result .answer-comparison .correct-answer {
  margin-bottom: 8px;
}
.exam-result .answer-label {
  font-weight: 600;
  color: #606266;
}
.exam-result .answer-value.wrong {
  color: #F56C6C;
}
.exam-result .answer-value.correct {
  color: #67C23A;
}
.exam-result .solution {
  margin-top: 12px;
  padding: 12px;
  background: #f0f9eb;
  border-radius: 8px;
  color: #606266;
}
.exam-result .solution-label {
  font-weight: 600;
  color: #67C23A;
}
.exam-result .result-actions {
  display: flex;
  justify-content: center;
  gap: 16px;
  margin-top: 32px;
  padding-top: 24px;
  border-top: 1px solid #ebeef5;
}

/* ========== 每日一练样式 ========== */
.daily-question { 
  background: #FFFFFF; 
  padding: 24px; 
  margin-bottom: 16px; 
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.daily-question .question-header { margin-bottom: 12px; }
.daily-question .question-content { 
  margin: 12px 0 16px; 
  font-size: 15px; 
  line-height: 1.8;
  color: #1D2129;
}
.daily-result { padding: 40px 0; }

/* ========== 学习记录样式 ========== */
.stat-box { 
  background: #165DFF; 
  padding: 24px; 
  border-radius: 12px; 
  text-align: center; 
  color: #FFFFFF; 
}
.stat-box.correct { background: #00B42A; }
.stat-box.wrong { background: #F53F3F; }
.stat-box .stat-number { 
  font-size: 32px; 
  font-weight: 700;
}
.stat-box .stat-text { 
  font-size: 14px; 
  opacity: 0.9; 
  margin-top: 8px; 
}

/* ========== 详情弹窗 ========== */
.node-detail-dialog .el-dialog__header {
  text-align: center;
  padding: 20px 24px 16px;
}
.node-detail-dialog .el-dialog__title {
  font-size: 18px;
  font-weight: 700;
  color: #1D2129;
}
.node-detail-dialog .el-dialog__body {
  padding: 20px 24px;
  max-height: 80vh;
  overflow-y: auto;
}
.node-detail-content {
  max-height: calc(80vh - 120px);
  overflow-y: auto;
}

/* 信息表格样式 */
.node-info-table .el-descriptions__label {
  background-color: #F5F7FA !important;
  font-weight: 600;
  color: #1D2129;
}
.node-info-table .el-descriptions__content {
  color: #1D2129;
}
.knowledge-tag {
  display: inline-block;
  background-color: #E8F3FF;
  color: #165DFF;
  padding: 4px 12px;
  border-radius: 4px;
  font-weight: 600;
}
.frequency-tag {
  display: inline-block;
  background-color: #FFF7E8;
  color: #FF7D00;
  padding: 4px 12px;
  border-radius: 4px;
  font-weight: 600;
}
.formula-cell .formula-display {
  font-size: 16px !important;
  text-align: center;
  display: block;
  background: #F5F7FA;
  padding: 16px;
  border-radius: 8px;
}

/* 难度星级 */
.node-info-table .el-rate__icon {
  color: #FFC107;
}

/* 历年真题区域 */
.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #1D2129;
  margin-bottom: 16px;
  padding-left: 8px;
  border-left: 3px solid #165DFF;
}
.exam-cards-container {
  max-height: 400px;
  overflow-y: auto;
  padding-right: 4px;
}
.exam-cards-container::-webkit-scrollbar {
  width: 6px;
}
.exam-cards-container::-webkit-scrollbar-thumb {
  background: #C9CDD4;
  border-radius: 3px;
}

/* 真题卡片样式 */
.exam-card {
  margin-bottom: 16px !important;
  border-radius: 8px !important;
  border: 1px solid #E5E6EB !important;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06) !important;
}
.exam-card .el-card__header {
  background-color: #F5F7FA;
  padding: 12px 16px;
  border-bottom: 1px solid #E5E6EB;
}
.exam-card-title {
  font-size: 14px;
  font-weight: 600;
  color: #1D2129;
}
.exam-card .el-card__body {
  padding: 16px;
}
.exam-content { 
  font-size: 14px; 
  line-height: 1.6; 
  margin-bottom: 12px; 
  color: #1D2129; 
}
.exam-answer { margin: 12px 0; }
.exam-detail { 
  padding: 12px; 
  background: #F5F7FA; 
  border-radius: 6px; 
  font-size: 14px; 
  line-height: 1.8;
  color: #4E5969;
  margin-top: 12px;
}

/* 查看答案按钮 - 浅蓝背景样式 */
.btn-answer {
  background-color: #E8F3FF !important;
  border: 1px solid #B3D4FF !important;
  border-radius: 6px !important;
  color: #165DFF !important;
  font-weight: 500 !important;
}
.btn-answer:hover {
  background-color: #D0E3FF !important;
  border-color: #B3D4FF !important;
  color: #165DFF !important;
}

.detail-card { margin-bottom: 12px; }
.detail-item { margin-bottom: 8px; }
.dialog-actions { 
  padding-top: 16px; 
  border-top: 1px solid #E5E6EB; 
}

/* ========== 卡片通用样式 ========== */
.el-card {
  border-radius: 12px !important;
  border: 1px solid #E5E6EB !important;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06) !important;
}
.el-card__header {
  border-bottom: 1px solid #E5E6EB;
  color: #1D2129;
  font-weight: 600;
  padding: 16px 24px;
}
.el-card__body {
  padding: 24px;
}

/* ========== Element Plus 覆盖样式 ========== */
.el-tabs__item.is-active {
  color: #165DFF !important;
  font-weight: 600;
}
.el-tabs__active-bar {
  background-color: #165DFF !important;
}
.el-tabs__nav-wrap::after {
  background-color: #E5E6EB !important;
}
.el-tag {
  border-radius: 4px !important;
}
.el-progress__text {
  color: #4E5969 !important;
}
.el-timeline-item__node {
  background-color: #165DFF !important;
}
.el-alert {
  border-radius: 8px !important;
}
.el-descriptions__label {
  color: #4E5969 !important;
}
.el-descriptions__content {
  color: #1D2129 !important;
}
.el-table th {
  background-color: #F5F7FA !important;
  color: #4E5969 !important;
}
.el-table__row:hover > td {
  background-color: #F5F7FA !important;
}
.el-dialog {
  border-radius: 12px !important;
}
.el-input-number .el-input__inner {
  border-radius: 6px !important;
}
.el-dialog__header {
  padding: 20px 24px;
}
.el-dialog__body {
  padding: 24px;
}

/* ========== el-tab-pane 样式调整 ========== */
.el-tab-pane {
  padding: 0 !important;
}

/* ========== 进度条主色 ========== */
.el-progress-bar__outer {
  background-color: #E8F3FF !important;
}

/* ========== KaTeX 公式样式 ========== */
/* 确保公式字号与正文一致，16px */
.katex, .katex * {
  font-size: 16px !important;
  line-height: 1.6 !important;
}
/* 显示公式（$$...$$）居中显示 */
.katex-display {
  margin: 12px 0 !important;
  text-align: center !important;
  overflow-x: auto;
  overflow-y: hidden;
  padding: 8px 0;
}
/* 公式与文字行高合适 */
.katex-display > .katex {
  vertical-align: middle !important;
}
/* 确保公式不与上下文字重叠 */
.question-content, .exam-content, .exercise-content, .chat-message .message-content,
.node-detail-content, .formula-display, .formula-text, .exam-detail {
  overflow-wrap: break-word;
  word-wrap: break-word;
}

/* ========== 统一表格样式 ========== */
.unified-table {
  border-collapse: collapse;
}
.unified-table th {
  background-color: #F5F7FA !important;
  color: #4E5969 !important;
  font-weight: 600;
  text-align: center;
}
.unified-table td {
  text-align: center;
  vertical-align: middle;
}
.unified-table .el-table__row {
  height: 48px;
}
.unified-table .el-table__row:nth-child(even) {
  background-color: #FAFAFA;
}
.unified-table .el-table__row:nth-child(odd) {
  background-color: #FFFFFF;
}
.unified-table .el-table__row:hover > td {
  background-color: #F5F7FA !important;
}
.unified-table th.el-table__cell,
.unified-table td.el-table__cell {
  border: 1px solid #E5E6EB;
}

/* ========== 操作按钮样式（左右并排） ========== */
.action-buttons {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.action-buttons .el-button {
  margin: 0;
}
/* 查看按钮样式 */
.btn-view {
  background-color: #E8F3FF !important;
  border: 1px solid #B3D4FF !important;
  color: #165DFF !important;
  border-radius: 6px !important;
  height: 32px;
  font-weight: 500;
}
.btn-view:hover {
  background-color: #D0E3FF !important;
  border-color: #94C1FF !important;
  color: #165DFF !important;
}
/* 删除按钮样式 */
.btn-delete {
  background-color: #FFF1F0 !important;
  border: 1px solid #FFCCC7 !important;
  color: #F53F3F !important;
  border-radius: 6px !important;
  height: 32px;
  font-weight: 500;
}
.btn-delete:hover {
  background-color: #FFCCC7 !important;
  border-color: #FFB4AB !important;
  color: #F53F3F !important;
}

/* 薄弱点操作按钮容器 */
.weak-point-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 薄弱点次要按钮样式 */
.weak-point-actions .btn-view {
  background-color: #E8F3FF !important;
  border: none !important;
  color: #165DFF !important;
  border-radius: 6px !important;
  height: 32px;
  padding: 0 12px;
  font-weight: 500;
  transition: background-color 0.2s ease;
}
.weak-point-actions .btn-view:hover {
  background-color: #D0E3FF !important;
  color: #165DFF !important;
}

/* 薄弱点加入路径按钮样式 */
.weak-point-actions .btn-add-path {
  background-color: #165DFF !important;
  border: none !important;
  color: #FFFFFF !important;
  border-radius: 6px !important;
  height: 32px;
  padding: 0 12px;
  font-weight: 500;
  transition: background-color 0.2s ease;
}
.weak-point-actions .btn-add-path:hover {
  background-color: #4080FF !important;
  color: #FFFFFF !important;
}

/* 薄弱点已加入路径按钮样式 */
.weak-point-actions .btn-add-path-disabled {
  background-color: #F2F3F5 !important;
  border: none !important;
  color: #909399 !important;
  border-radius: 6px !important;
  height: 32px;
  padding: 0 12px;
  font-weight: 500;
  cursor: not-allowed;
}

/* 表格行高统一 */
.el-table__row {
  height: 64px !important;
}

/* ========== 学习记录标签样式 ========== */
.tag-practice {
  background-color: #F6FFED !important;
  border-color: #B7EB8F !important;
  color: #00B42A !important;
  border-radius: 4px !important;
}

/* ========== 学习记录页面样式 ========== */
.record-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.record-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #1D2129;
}
.record-actions {
  display: flex;
  gap: 8px;
}

/* ========== 登录/注册对话框 - 现代科技风 ========== */

/* 对话框遮罩 - 毛玻璃背景 */
.auth-dialog .el-overlay {
  background: rgba(22, 93, 255, 0.06) !important;
  backdrop-filter: blur(4px);
}

/* 去除 Element Plus 默认对话框标题和 body 样式 */
.auth-dialog.el-dialog {
  background: transparent !important;
  box-shadow: none !important;
  border-radius: 16px !important;
  overflow: visible !important;
}
.auth-dialog .el-dialog__header {
  display: none !important;
}
.auth-dialog .el-dialog__body {
  padding: 0 !important;
  background: transparent !important;
}

/* 表单卡片容器 - 毛玻璃效果 */
.auth-container {
  position: relative;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-radius: 16px;
  padding: 48px 40px 40px;
  box-shadow: 
    0 8px 32px rgba(22, 93, 255, 0.08),
    0 2px 8px rgba(0, 0, 0, 0.04),
    inset 0 0 0 1px rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.6);
  overflow: hidden;
}

/* 标题区域 */
.auth-title-area {
  text-align: center;
  margin-bottom: 28px;
}
.auth-icon-circle {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #409EFF, #66b1ff);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}
.auth-title {
  font-size: 24px;
  font-weight: 700;
  color: #1D2129;
  margin: 0 0 6px;
  letter-spacing: 1px;
}
.auth-subtitle {
  font-size: 13px;
  color: #86909C;
  margin: 0;
}

/* Tab 切换 */
.auth-tabs {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  margin-bottom: 28px;
}
.auth-tab {
  font-size: 15px;
  color: #86909C;
  cursor: pointer;
  padding: 4px 0;
  transition: all 0.3s ease;
  position: relative;
  user-select: none;
}
.auth-tab:hover {
  color: #409EFF;
}
.auth-tab.active {
  color: #409EFF;
  font-weight: 600;
}
.auth-tab.active::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 50%;
  transform: translateX(-50%);
  width: 20px;
  height: 2px;
  background: #409EFF;
  border-radius: 1px;
}
.auth-tab-divider {
  color: #E5E6EB;
  font-size: 14px;
  user-select: none;
}

/* 表单 */
.auth-form {
  max-width: 100%;
}

/* 输入框组 */
.auth-input-group {
  margin-bottom: 20px;
}
.auth-input-group:last-of-type {
  margin-bottom: 30px;
}

/* 输入框样式 */
.auth-input .el-input__wrapper {
  height: 44px;
  border-radius: 8px;
  padding: 0 12px;
  box-shadow: 0 0 0 1px #DCDFE6 inset !important;
  background: #FFFFFF;
  transition: all 0.3s ease;
}
.auth-input .el-input__wrapper:hover {
  box-shadow: 0 0 0 1px #C0C4CC inset !important;
}
.auth-input .el-input__wrapper.is-focus {
  box-shadow: 0 0 0 1px #409EFF inset, 0 0 0 3px rgba(64, 158, 255, 0.12) !important;
}
.auth-input .el-input__inner {
  height: 44px;
  font-size: 14px;
  color: #1D2129;
}
.auth-input .el-input__inner::placeholder {
  color: #C0C4CC;
}
.auth-input .el-input__prefix {
  margin-right: 8px;
}
.auth-input .el-input__prefix-inner .el-icon {
  font-size: 18px;
  color: #C0C4CC;
  transition: color 0.3s ease;
}
.auth-input .el-input__wrapper.is-focus .el-input__prefix-inner .el-icon {
  color: #409EFF;
}

/* 按钮样式 */
.auth-btn {
  width: 100%;
  height: 44px;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 4px;
  border: none;
  background: linear-gradient(135deg, #409EFF, #66b1ff);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}
.auth-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(64, 158, 255, 0.35);
  background: linear-gradient(135deg, #337ecc, #409EFF);
}
.auth-btn:active {
  transform: translateY(0);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.25);
}
.auth-btn.is-loading {
  background: linear-gradient(135deg, #a0cfff, #c6e2ff);
}
.auth-btn-register {
  background: linear-gradient(135deg, #409EFF, #66b1ff);
}

/* 底部链接 */
.auth-footer {
  text-align: center;
  margin-top: 0;
}
.auth-footer-text {
  font-size: 13px;
  color: #666;
}
.auth-footer-link {
  color: #409EFF;
  cursor: pointer;
  font-weight: 600;
  transition: color 0.3s ease;
  margin-left: 2px;
}
.auth-footer-link:hover {
  color: #66b1ff;
  text-decoration: underline;
}

/* 关闭按钮 */
.auth-close {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  background: rgba(0, 0, 0, 0.03);
}
.auth-close:hover {
  background: rgba(0, 0, 0, 0.06);
  transform: rotate(90deg);
}
.auth-close-icon {
  font-size: 12px;
  color: #86909C;
  line-height: 1;
}

/* 响应式 */
@media screen and (max-width: 480px) {
  .auth-container {
    padding: 36px 20px 32px;
    width: 90vw;
    margin: 0 auto;
  }
  .auth-title {
    font-size: 20px;
  }
  .auth-icon-circle {
    width: 48px;
    height: 48px;
  }
  .auth-icon-circle .el-icon {
    font-size: 24px !important;
  }
}
</style>
